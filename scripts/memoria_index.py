#!/usr/bin/env python3
"""
Indexador de memoria para Memoria Paraguay.
Lee MEMORY.md y archivos de diario, genera embeddings y almacena en SQLite.
"""

import sqlite3
import glob
import os
import re
from datetime import datetime
from pathlib import Path
from typing import List, Tuple, Dict, Any
import hashlib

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
MODEL_NAME = "all-MiniLM-L6-v2"  # Modelo pequeño y rápido
CHUNK_SIZE = 500  # Caracteres por chunk
OVERLAP = 50      # Solapamiento entre chunks

def init_db() -> sqlite3.Connection:
    """Inicializa la base de datos SQLite."""
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS chunks (
            id INTEGER PRIMARY KEY,
            file_path TEXT NOT NULL,
            start_line INTEGER NOT NULL,
            end_line INTEGER NOT NULL,
            chunk_text TEXT NOT NULL,
            embedding BLOB,
            chunk_hash TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(file_path, chunk_hash)
        )
    """)
    conn.execute("""
        CREATE INDEX IF NOT EXISTS idx_file_path ON chunks(file_path)
    """)
    conn.execute("""
        CREATE VIRTUAL TABLE IF NOT EXISTS chunks_fts USING fts5(
            chunk_text,
            file_path,
            content='chunks',
            content_rowid='id'
        )
    """)
    conn.commit()
    return conn

def split_into_chunks(text: str, file_path: str) -> List[Tuple[int, int, str]]:
    """
    Divide texto en chunks con solapamiento.
    Retorna lista de (start_line, end_line, chunk_text).
    """
    lines = text.split('\n')
    chunks = []

    # Para archivos pequeños, usar párrafos naturales
    if len(lines) < 50:
        current_chunk = []
        current_start = 1
        for i, line in enumerate(lines, 1):
            current_chunk.append(line)
            # Romper en líneas vacías o encabezados Markdown
            if line.strip() == '' or line.startswith('# '):
                if current_chunk and len('\n'.join(current_chunk)) > 50:
                    chunk_text = '\n'.join(current_chunk)
                    chunks.append((current_start, i, chunk_text))
                    current_chunk = []
                    current_start = i + 1
        if current_chunk:
            chunk_text = '\n'.join(current_chunk)
            chunks.append((current_start, len(lines), chunk_text))
    else:
        # Para archivos grandes, chunks por tamaño
        current_chunk = []
        current_size = 0
        current_start = 1
        for i, line in enumerate(lines, 1):
            current_chunk.append(line)
            current_size += len(line)
            if current_size >= CHUNK_SIZE:
                chunk_text = '\n'.join(current_chunk)
                chunks.append((current_start, i, chunk_text))
                # Mantener solapamiento
                overlap_lines = []
                overlap_size = 0
                for j in range(len(current_chunk)-1, -1, -1):
                    if overlap_size + len(current_chunk[j]) > OVERLAP:
                        break
                    overlap_lines.insert(0, current_chunk[j])
                    overlap_size += len(current_chunk[j])
                current_chunk = overlap_lines
                current_start = i - len(overlap_lines) + 1
                current_size = overlap_size
        if current_chunk:
            chunk_text = '\n'.join(current_chunk)
            chunks.append((current_start, len(lines), chunk_text))

    return chunks

def get_memory_files() -> List[str]:
    """Obtiene lista de archivos de memoria para indexar."""
    files = []

    # MEMORY.md
    memory_path = os.path.join(MEMORY_DIR, "MEMORY.md")
    if os.path.exists(memory_path):
        files.append(memory_path)

    # Archivos diarios
    daily_patterns = [
        os.path.join(MEMORY_DIR, "memory", "*.md"),
        os.path.join(MEMORY_DIR, "daily", "*.md"),
    ]
    for pattern in daily_patterns:
        files.extend(glob.glob(pattern))

    # Filtrar solo archivos Markdown existentes
    return [f for f in files if os.path.exists(f) and f.endswith('.md')]

def process_file(file_path: str, model: SentenceTransformer, conn: sqlite3.Connection) -> int:
    """Procesa un archivo, genera embeddings y almacena en DB."""
    rel_path = os.path.relpath(file_path, MEMORY_DIR)

    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
    except Exception as e:
        print(f"  Error leyendo {file_path}: {e}")
        return 0

    # Dividir en chunks
    chunks = split_into_chunks(content, file_path)
    if not chunks:
        return 0

    # Obtener chunks existentes para este archivo
    cursor = conn.cursor()
    cursor.execute("SELECT chunk_hash FROM chunks WHERE file_path = ?", (rel_path,))
    existing_hashes = {row[0] for row in cursor.fetchall()}

    new_count = 0
    for start_line, end_line, chunk_text in chunks:
        # Calcular hash del chunk
        chunk_hash = hashlib.sha256(chunk_text.encode('utf-8')).hexdigest()

        if chunk_hash in existing_hashes:
            continue  # Ya existe, saltar

        # Generar embedding
        try:
            embedding = model.encode(chunk_text)
            embedding_blob = np.array(embedding, dtype=np.float32).tobytes()
        except Exception as e:
            print(f"  Error generando embedding: {e}")
            embedding_blob = None

        # Insertar en DB
        cursor.execute("""
            INSERT INTO chunks (file_path, start_line, end_line, chunk_text, embedding, chunk_hash)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (rel_path, start_line, end_line, chunk_text, embedding_blob, chunk_hash))

        new_count += 1

    # Actualizar FTS
    if new_count > 0:
        cursor.execute("""
            INSERT INTO chunks_fts (rowid, chunk_text, file_path)
            SELECT id, chunk_text, file_path FROM chunks
            WHERE file_path = ? AND id > (SELECT COALESCE(MAX(rowid), 0) FROM chunks_fts)
        """, (rel_path,))

    conn.commit()
    return new_count

def main():
    """Función principal de indexación."""
    print("=== Indexador de Memoria Paraguay ===")

    if not HAS_DEPS:
        print("Instala dependencias: pip install sentence-transformers numpy")
        return

    # Verificar directorio de memoria
    if not os.path.exists(MEMORY_DIR):
        print(f"Directorio de memoria no encontrado: {MEMORY_DIR}")
        print("Creando estructura básica...")
        os.makedirs(os.path.join(MEMORY_DIR, "memory"), exist_ok=True)
        os.makedirs(os.path.join(MEMORY_DIR, "index"), exist_ok=True)

        # Crear MEMORY.md básico
        memory_path = os.path.join(MEMORY_DIR, "MEMORY.md")
        if not os.path.exists(memory_path):
            with open(memory_path, 'w', encoding='utf-8') as f:
                f.write("# Memoria a Largo Plazo\n\n")
                f.write("Esta es tu memoria a largo plazo. Aquí guardas decisiones, preferencias y hechos duraderos.\n")

    # Inicializar DB
    print("Inicializando base de datos...")
    conn = init_db()

    # Cargar modelo (puede tardar en primera ejecución)
    print(f"Cargando modelo {MODEL_NAME}...")
    try:
        model = SentenceTransformer(MODEL_NAME)
    except Exception as e:
        print(f"Error cargando modelo: {e}")
        print("Descargando modelo...")
        model = SentenceTransformer(MODEL_NAME)

    # Obtener archivos
    files = get_memory_files()
    print(f"Encontrados {len(files)} archivos para indexar")

    # Procesar cada archivo
    total_new = 0
    for file_path in files:
        print(f"Procesando: {os.path.basename(file_path)}")
        new_chunks = process_file(file_path, model, conn)
        total_new += new_chunks
        if new_chunks > 0:
            print(f"  → Añadidos {new_chunks} nuevos chunks")

    # Estadísticas
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM chunks")
    total_chunks = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(DISTINCT file_path) FROM chunks")
    total_files = cursor.fetchone()[0]

    print(f"\n=== Resumen ===")
    print(f"Archivos indexados: {total_files}")
    print(f"Chunks totales: {total_chunks}")
    print(f"Chunks nuevos añadidos: {total_new}")
    print(f"Base de datos: {DB_PATH}")

    conn.close()
    print("Indexación completada.")

if __name__ == "__main__":
    main()