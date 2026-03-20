#!/usr/bin/env python3
"""
Script de instalación para Memoria Paraguay.
Verifica dependencias y configura estructura inicial.
"""

import subprocess
import sys
import os
from pathlib import Path

def run_command(cmd, description):
    """Ejecuta un comando y muestra resultado."""
    print(f"→ {description}...")
    try:
        result = subprocess.run(cmd, shell=True, check=True, capture_output=True, text=True)
        print(f"  ✓ Completado")
        return True
    except subprocess.CalledProcessError as e:
        print(f"  ✗ Error: {e.stderr.strip() if e.stderr else e}")
        return False

def check_python_deps():
    """Verifica dependencias Python."""
    print("Verificando dependencias Python...")

    deps = [
        ("sentence-transformers", "pip install sentence-transformers"),
        ("numpy", "pip install numpy"),
    ]

    missing = []
    for dep, install_cmd in deps:
        try:
            __import__(dep.replace("-", "_"))
            print(f"  ✓ {dep}")
        except ImportError:
            print(f"  ✗ {dep} faltante")
            missing.append(install_cmd)

    return missing

def create_memory_structure():
    """Crea estructura de directorios y archivos básicos."""
    mem_dir = os.path.expanduser("~/.claude/projects/-root/memory")
    paths = [
        mem_dir,
        os.path.join(mem_dir, "memory"),
        os.path.join(mem_dir, "index"),
    ]

    for path in paths:
        Path(path).mkdir(parents=True, exist_ok=True)
        print(f"  ✓ Directorio: {path}")

    # MEMORY.md básico
    memory_file = os.path.join(mem_dir, "MEMORY.md")
    if not os.path.exists(memory_file):
        with open(memory_file, 'w', encoding='utf-8') as f:
            f.write("# Memoria a Largo Plazo\n\n")
            f.write("## Preferencias\n")
            f.write("- Añade tus preferencias aquí\n\n")
            f.write("## Decisiones de diseño\n")
            f.write("- Decisiones importantes del proyecto\n\n")
            f.write("## Hechos del proyecto\n")
            f.write("- Información duradera\n")
        print(f"  ✓ Archivo: {memory_file}")

    # Diario de hoy
    from datetime import datetime
    today = datetime.now().strftime("%Y-%m-%d")
    daily_file = os.path.join(mem_dir, "memory", f"{today}.md")
    if not os.path.exists(daily_file):
        with open(daily_file, 'w', encoding='utf-8') as f:
            f.write(f"# {today}\n\n")
            f.write("## Sesión actual\n")
            f.write("- Instalando Memoria Paraguay\n")
        print(f"  ✓ Archivo: {daily_file}")

    return mem_dir

def main():
    """Función principal."""
    print("=== Configuración de Memoria Paraguay ===\n")

    # 1. Verificar Python
    print("1. Verificando Python...")
    if sys.version_info < (3, 7):
        print(f"  ✗ Python 3.7+ requerido. Tienes {sys.version}")
        return False
    print(f"  ✓ Python {sys.version_info.major}.{sys.version_info.minor}")

    # 2. Verificar dependencias
    print("\n2. Verificando dependencias...")
    missing_deps = check_python_deps()
    if missing_deps:
        print("\nDependencias faltantes. Instalar con:")
        for cmd in missing_deps:
            print(f"  {cmd}")

        install = input("\n¿Instalar automáticamente? (s/n): ").lower().strip()
        if install == 's':
            for cmd in missing_deps:
                if not run_command(cmd, f"Instalando {cmd.split()[2]}"):
                    return False
        else:
            print("Instala manualmente las dependencias y vuelve a ejecutar.")
            return False

    # 3. Crear estructura
    print("\n3. Creando estructura de memoria...")
    mem_dir = create_memory_structure()

    # 4. Indexar inicialmente
    print("\n4. Indexación inicial...")
    index_script = os.path.join(os.path.dirname(__file__), "memoria_index.py")
    if os.path.exists(index_script):
        try:
            subprocess.run([sys.executable, index_script], check=True)
            print("  ✓ Indexación completada")
        except subprocess.CalledProcessError as e:
            print(f"  ✗ Error en indexación: {e}")
            print("  Puedes ejecutar manualmente después: python memoria_index.py")
    else:
        print(f"  ✗ Script no encontrado: {index_script}")

    # 5. Resumen
    print("\n=== Configuración completada ===")
    print(f"\nDirectorio de memoria: {mem_dir}")
    print("Scripts disponibles:")
    print(f"  • Indexar: python {os.path.join(os.path.dirname(__file__), 'memoria_index.py')}")
    print(f"  • Buscar: python {os.path.join(os.path.dirname(__file__), 'memoria_search.py')} 'consulta'")
    print(f"  • Estado: python {os.path.join(os.path.dirname(__file__), 'memoria_status.py')}")

    print("\nUso en Claude Code:")
    print("  La skill 'memoria-paraguay' se activa automáticamente.")
    print("  Di 'memoria paraguay' o 'búsqueda vectorial' para usar.")

    return True

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)