#!/usr/bin/env python3
"""
Muestra el estado de Memoria Paraguay.
"""

import sqlite3
import os
import sys
from datetime import datetime
from pathlib import Path

MEMORY_DIR = os.path.expanduser("~/.claude/projects/-root/memory")
DB_PATH = os.path.join(MEMORY_DIR, "index", "memoria.db")

def get_db_status():
    """Obtiene estado de la base de datos."""
    if not os.path.exists(DB_PATH):
        return None

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    stats = {}

    # Conteo básico
    cursor.execute("SELECT COUNT(*) FROM chunks")
    stats['total_chunks'] = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(DISTINCT file_path) FROM chunks")
    stats['total_files'] = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM chunks WHERE embedding IS NOT NULL")
    stats['chunks_with_embeddings'] = cursor.fetchone()[0]

    # Última actualización
    cursor.execute("SELECT MAX(created_at) FROM chunks")
    stats['last_updated'] = cursor.fetchone()[0]

    # Tamaño de la DB
    stats['db_size_mb'] = os.path.getsize(DB_PATH) / (1024 * 1024)

    # Archivos indexados
    cursor.execute("SELECT file_path, COUNT(*) as chunk_count FROM chunks GROUP BY file_path ORDER BY chunk_count DESC")
    stats['files'] = cursor.fetchall()

    conn.close()
    return stats

def get_memory_files_status():
    """Obtiene estado de los archivos de memoria."""
    memory_files = []

    # MEMORY.md
    memory_path = os.path.join(MEMORY_DIR, "MEMORY.md")
    if os.path.exists(memory_path):
        size = os.path.getsize(memory_path)
        with open(memory_path, 'r', encoding='utf-8') as f:
            lines = len(f.readlines())
        memory_files.append(("MEMORY.md", lines, size))

    # Archivos diarios
    daily_dirs = ["memory", "daily"]
    for dir_name in daily_dirs:
        dir_path = os.path.join(MEMORY_DIR, dir_name)
        if os.path.exists(dir_path):
            for md_file in Path(dir_path).glob("*.md"):
                size = md_file.stat().st_size
                with open(md_file, 'r', encoding='utf-8') as f:
                    lines = len(f.readlines())
                rel_path = os.path.relpath(md_file, MEMORY_DIR)
                memory_files.append((rel_path, lines, size))

    return memory_files

def main():
    """Función principal."""
    print("=== Estado de Memoria Paraguay ===\n")

    # Verificar directorio
    if not os.path.exists(MEMORY_DIR):
        print("Directorio de memoria no encontrado.")
        print(f"Ubicación esperada: {MEMORY_DIR}")
        print("\nCrear estructura con: python memoria_index.py")
        return

    # Estado de archivos
    memory_files = get_memory_files_status()
    print("📁 Archivos de memoria:")
    if not memory_files:
        print("   No hay archivos de memoria.")
    else:
        for path, lines, size in memory_files:
            size_kb = size / 1024
            print(f"   • {path}: {lines} líneas, {size_kb:.1f} KB")

    # Estado de base de datos
    db_stats = get_db_status()
    print("\n🗄️  Base de datos indexada:")
    if db_stats is None:
        print("   No existe. Ejecutar: python memoria_index.py")
    else:
        print(f"   • Chunks totales: {db_stats['total_chunks']}")
        print(f"   • Archivos indexados: {db_stats['total_files']}")
        print(f"   • Chunks con embeddings: {db_stats['chunks_with_embeddings']}")
        print(f"   • Tamaño DB: {db_stats['db_size_mb']:.2f} MB")
        if db_stats['last_updated']:
            print(f"   • Última actualización: {db_stats['last_updated']}")

        # Archivos indexados
        if db_stats['files']:
            print("\n   Archivos indexados:")
            for file_path, chunk_count in db_stats['files'][:10]:  # Mostrar solo primeros 10
                print(f"     • {file_path}: {chunk_count} chunks")
            if len(db_stats['files']) > 10:
                print(f"     ... y {len(db_stats['files']) - 10} más")

    # Recomendaciones
    print("\n💡 Recomendaciones:")
    if db_stats is None:
        print("   1. Ejecuta: python memoria_index.py")
    else:
        # Verificar si hay archivos nuevos no indexados
        indexed_files = set([f[0] for f in db_stats['files']]) if db_stats['files'] else set()
        current_files = set([f[0] for f in memory_files])
        new_files = current_files - indexed_files

        if new_files:
            print(f"   1. Hay {len(new_files)} archivos nuevos para indexar.")
            print("      Ejecuta: python memoria_index.py")
        else:
            print("   1. Índice actualizado.")

        # Verificar chunks sin embeddings
        if db_stats['chunks_with_embeddings'] < db_stats['total_chunks']:
            missing = db_stats['total_chunks'] - db_stats['chunks_with_embeddings']
            print(f"   2. {missing} chunks sin embeddings.")
            print("      Reindexa: python memoria_index.py")

    print("\n🔧 Comandos útiles:")
    print("   • Indexar: python memoria_index.py")
    print("   • Buscar: python memoria_search.py 'tu consulta'")
    print("   • Estado: python memoria_status.py")
    print("   • Ayuda: python memoria_search.py --help")

if __name__ == "__main__":
    main()