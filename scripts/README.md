# Scripts de Memoria Paraguay

Scripts Python para implementar memoria vectorial y semántica inspirada en OpenClaw, adaptada para Claude Code.

## Requisitos

```bash
pip install sentence-transformers numpy
```

## Estructura

- `memoria_index.py` - Indexa archivos de memoria (MEMORY.md, memory/*.md)
- `memoria_search.py` - Búsqueda híbrida (texto + semántica)
- `memoria_status.py` - Muestra estado del sistema

## Uso

### 1. Primera configuración

```bash
# Crear directorio de memoria (si no existe)
mkdir -p ~/.claude/projects/-root/memory/
mkdir -p ~/.claude/projects/-root/memory/memory/
mkdir -p ~/.claude/projects/-root/memory/index/

# Crear MEMORY.md básico
echo "# Memoria a Largo Plazo" > ~/.claude/projects/-root/memory/MEMORY.md
echo "" >> ~/.claude/projects/-root/memory/MEMORY.md
echo "Decisiones y preferencias importantes." >> ~/.claude/projects/-root/memory/MEMORY.md
```

### 2. Indexar memoria

```bash
python memoria_index.py
```

Esto:
- Busca `MEMORY.md` y `memory/*.md` o `daily/*.md`
- Divide en chunks inteligentes
- Genera embeddings con `all-MiniLM-L6-v2`
- Almacena en SQLite con FTS5

### 3. Buscar

```bash
# Búsqueda híbrida (predeterminada)
python memoria_search.py "consulta sobre componentes"

# Solo texto
python memoria_search.py --type text "palabra exacta"

# Solo semántica
python memoria_search.py --type semantic "significado similar"

# Más resultados
python memoria_search.py --limit 10 "consulta"

# Peso personalizado (semántico vs textual)
python memoria_search.py --semantic-weight 0.8 --text-weight 0.2 "consulta"
```

### 4. Estado

```bash
python memoria_status.py
```

Muestra:
- Archivos de memoria
- Chunks indexados
- Base de datos
- Recomendaciones

## Integración con Claude Code

### Desde Claude Code (usando Bash)

```bash
# Indexar memoria desde Claude
python /root/memoria-paraguay/scripts/memoria_index.py

# Buscar desde Claude
python /root/memoria-paraguay/scripts/memoria_search.py "¿Qué decidimos sobre la base de datos?"
```

### En skill de Claude Code

La skill `memoria-paraguay` activa automáticamente estas funcionalidades cuando detecta:
- "memoria paraguay"
- "búsqueda vectorial"
- "embeddings"
- "recordar similar"

## Configuración avanzada

### Cambiar modelo de embeddings

Editar `MEMORY_DIR` y `MODEL_NAME` en los scripts:
- `all-MiniLM-L6-v2` (predeterminado, 384 dimensiones)
- `paraphrase-MiniLM-L3-v2` (más rápido)
- `all-mpnet-base-v2` (mejor calidad, más lento)

### Directorios personalizados

Los scripts usan `~/.claude/projects/-root/memory/` por defecto. Cambiar `MEMORY_DIR` si usas otro proyecto.

### Base de datos

SQLite con:
- Tabla `chunks`: texto y embeddings
- FTS5: búsqueda textual rápida
- Índice incremental: solo archivos modificados

## Compatibilidad con OpenClaw

Los scripts siguen el mismo patrón que OpenClaw:
- MEMORY.md para memoria a largo plazo
- memory/YYYY-MM-DD.md para diarios
- Búsqueda híbrida (BM25 + vectores)
- Embeddings locales (sin API)

## Solución de problemas

### "No module named 'sentence_transformers'"
```bash
pip install sentence-transformers
```

### "Database not found"
```bash
python memoria_index.py
```

### "No memory files found"
Crear MEMORY.md y archivos diarios.

### Modelo lento en primera ejecución
El modelo se descarga automáticamente (~80 MB). Paciencia.

## Rendimiento

- Indexación: ~1000 chunks/minuto
- Búsqueda: < 1 segundo para 10k chunks
- Memoria: ~100 MB para modelo + embeddings

## Licencia

Uso libre. Inspirado en OpenClaw (MIT).