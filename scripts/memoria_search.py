#!/usr/bin/env python3
"""
Buscador de memoria para Memoria Paraguay.
Búsqueda híbrida: texto (FTS) + semántica (embeddings).
"""

import sqlite3
import os
import sys
import argparse
from typing import List, Dict, Any, Tuple
import numpy as np

try:
    from sentence_transformers import SentenceTransformer
    import numpy as np
    HAS_DEPS = True
except ImportError:
    HAS_DEPS = False
    print("Instala las dependencias: pip install sentence-transformers numpy")

# Configuración
MEMORY_DIR = os.path.expanduser("~/.claude/projects/-root/memory")
DB_PATH = os.path.join(MEMORY_DIR, "index", "memoria.db")
MODEL_NAME = "all-MiniLM-L6-v2"

def load_model():
    """Carga el modelo de embeddings."""
    if not HAS_DEPS:
        return None
    try:
        return SentenceTransformer(MODEL_NAME)
    except Exception as e:
        print(f"Error cargando modelo: {e}")
        return None

def text_search(query: str, limit: int = 10) -> List[Dict[str, Any]]:
    """Búsqueda por texto usando FTS5."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    # Búsqueda FTS
    cursor.execute("""
        SELECT
            c.id,
            c.file_path,
            c.start_line,
            c.end_line,
            c.chunk_text,
            snippets(chunks_fts, 0, '**', '**', '...', 20) as snippet,
            length(c.chunk_text) as text_len
        FROM chunks_fts
        JOIN chunks c ON c.id = chunks_fts.rowid
        WHERE chunks_fts MATCH ?
        ORDER BY rank
        LIMIT ?
    """, (query, limit))

    results = []
    for row in cursor.fetchall():
        results.append({
            'id': row['id'],
            'path': row['file_path'],
            'start_line': row['start_line'],
            'end_line': row['end_line'],
            'text': row['chunk_text'],
            'snippet': row['snippet'],
            'score': None,  # FTS no da score numérico directamente
            'type': 'text'
        })

    conn.close()
    return results

def semantic_search(query: str, model: SentenceTransformer, limit: int = 10) -> List[Dict[str, Any]]:
    """Búsqueda semántica por similitud de embeddings."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    # Generar embedding de la consulta
    query_embedding = model.encode(query)
    query_vector = np.array(query_embedding, dtype=np.float32)

    # Obtener todos los chunks con embeddings
    cursor.execute("""
        SELECT id, file_path, start_line, end_line, chunk_text, embedding
        FROM chunks
        WHERE embedding IS NOT NULL
    """)

    chunks = []
    for row in cursor.fetchall():
        chunks.append({
            'id': row['id'],
            'path': row['file_path'],
            'start_line': row['start_line'],
            'end_line': row['end_line'],
            'text': row['chunk_text'],
            'embedding': row['embedding']
        })

    if not chunks:
        return []

    # Calcular similitudes
    results = []
    for chunk in chunks:
        chunk_vector = np.frombuffer(chunk['embedding'], dtype=np.float32)
        similarity = float(np.dot(query_vector, chunk_vector) /
                         (np.linalg.norm(query_vector) * np.linalg.norm(chunk_vector) + 1e-10))

        results.append({
            'id': chunk['id'],
            'path': chunk['path'],
            'start_line': chunk['start_line'],
            'end_line': chunk['end_line'],
            'text': chunk['text'],
            'snippet': chunk['text'][:200] + ('...' if len(chunk['text']) > 200 else ''),
            'score': similarity,
            'type': 'semantic'
        })

    # Ordenar por similitud descendente
    results.sort(key=lambda x: x['score'], reverse=True)
    return results[:limit]

def hybrid_search(query: str, model: SentenceTransformer, limit: int = 10,
                  semantic_weight: float = 0.7, text_weight: float = 0.3) -> List[Dict[str, Any]]:
    """Búsqueda híbrida combinando resultados textuales y semánticos."""
    text_results = text_search(query, limit * 2)
    semantic_results = semantic_search(query, model, limit * 2)

    # Normalizar scores
    if text_results:
        # Para FTS, asignar scores basados en posición
        for i, res in enumerate(text_results):
            res['normalized_score'] = 1.0 / (i + 1)  # Score decreciente por posición

    if semantic_results:
        # Normalizar scores semánticos a [0, 1]
        scores = [r['score'] for r in semantic_results if r['score'] is not None]
        if scores:
            max_score = max(scores)
            min_score = min(scores)
            score_range = max_score - min_score if max_score > min_score else 1.0
            for res in semantic_results:
                if res['score'] is not None:
                    res['normalized_score'] = (res['score'] - min_score) / score_range
                else:
                    res['normalized_score'] = 0.0

    # Combinar resultados
    combined = {}
    for res in text_results:
        if 'normalized_score' in res:
            res['combined_score'] = res['normalized_score'] * text_weight
            combined[res['id']] = res

    for res in semantic_results:
        if res['id'] in combined:
            # Ya existe, sumar scores
            combined[res['id']]['combined_score'] += res.get('normalized_score', 0) * semantic_weight
            combined[res['id']]['type'] = 'hybrid'
        else:
            res['combined_score'] = res.get('normalized_score', 0) * semantic_weight
            combined[res['id']] = res

    # Ordenar por score combinado
    sorted_results = sorted(combined.values(), key=lambda x: x.get('combined_score', 0), reverse=True)
    return sorted_results[:limit]

def format_result(result: Dict[str, Any]) -> str:
    """Formatea un resultado para mostrar."""
    lines = []
    lines.append(f"📄 {result['path']}:{result['start_line']}-{result['end_line']}")
    if result['type'] != 'text' and result.get('score') is not None:
        lines.append(f"   Similitud: {result['score']:.3f}")
    if 'snippet' in result:
        lines.append(f"   {result['snippet']}")
    else:
        lines.append(f"   {result['text'][:200]}...")
    lines.append("")  # Línea vacía
    return '\n'.join(lines)

def main():
    """Función principal de búsqueda."""
    parser = argparse.ArgumentParser(description="Buscador de Memoria Paraguay")
    parser.add_argument("query", help="Consulta de búsqueda")
    parser.add_argument("--limit", "-l", type=int, default=5, help="Número máximo de resultados")
    parser.add_argument("--type", "-t", choices=["text", "semantic", "hybrid"],
                       default="hybrid", help="Tipo de búsqueda")
    parser.add_argument("--semantic-weight", type=float, default=0.7,
                       help="Peso para búsqueda semántica (híbrida)")
    parser.add_argument("--text-weight", type=float, default=0.3,
                       help="Peso para búsqueda textual (híbrida)")
    parser.add_argument("--verbose", "-v", action="store_true",
                       help="Mostrar información detallada")

    args = parser.parse_args()

    print(f"=== Memoria Paraguay - Buscando: '{args.query}' ===\n")

    # Verificar base de datos
    if not os.path.exists(DB_PATH):
        print("Error: Base de datos no encontrada.")
        print("Ejecuta primero: python memoria_index.py")
        sys.exit(1)

    # Cargar modelo si es necesario
    model = None
    if args.type in ["semantic", "hybrid"]:
        if not HAS_DEPS:
            print("Error: Se necesitan sentence-transformers para búsqueda semántica.")
            print("Instala: pip install sentence-transformers numpy")
            sys.exit(1)
        model = load_model()
        if model is None:
            print("Error: No se pudo cargar el modelo de embeddings.")
            sys.exit(1)

    # Realizar búsqueda
    if args.type == "text":
        results = text_search(args.query, args.limit)
    elif args.type == "semantic":
        results = semantic_search(args.query, model, args.limit)
    else:  # hybrid
        results = hybrid_search(args.query, model, args.limit,
                               args.semantic_weight, args.text_weight)

    # Mostrar resultados
    if not results:
        print("No se encontraron resultados.")
        return

    print(f"Encontrados {len(results)} resultados:\n")
    for i, result in enumerate(results, 1):
        print(f"{i}. {format_result(result)}")

    # Estadísticas si verbose
    if args.verbose:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM chunks")
        total_chunks = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(DISTINCT file_path) FROM chunks")
        total_files = cursor.fetchone()[0]
        conn.close()

        print(f"\n=== Estadísticas ===")
        print(f"Total chunks indexados: {total_chunks}")
        print(f"Total archivos indexados: {total_files}")
        print(f"Tipo de búsqueda: {args.type}")

if __name__ == "__main__":
    main()