# Memoria Paraguay

Sistema de memoria vectorial y semántica inspirado en OpenClaw, adaptado para Claude Code. Implementa búsqueda por similitud semántica sobre archivos de memoria Markdown con scripts Python listos para usar.

## Características

- **Memoria en Markdown**: MEMORY.md (largo plazo) + memory/YYYY-MM-DD.md (diarios)
- **Embeddings vectoriales locales**: Usa `sentence-transformers` (sin API keys)
- **Índice SQLite**: Almacena embeddings con búsqueda FTS5
- **Búsqueda híbrida**: Combina búsqueda textual (FTS) y vectorial (similitud coseno)
- **Scripts listos**: Python scripts incluidos
- **Integración con Claude Code**: Skill que activa automáticamente funcionalidades de memoria
- **Compatibilidad con OpenClaw**: Sigue el mismo patrón de estructura de memoria

## Instalación como plugin de Claude Code

### 1. Instalar el plugin

```bash
# Clonar el repositorio (ajusta la ruta)
cd ~/.claude/plugins/
git clone https://github.com/tu-usuario/memoria-paraguay.git
```

### 2. Configurar dependencias

```bash
pip install sentence-transformers numpy
```

### 3. Crear estructura de memoria

```bash
# Directorio de memoria de Claude Code
mkdir -p ~/.claude/projects/-root/memory/
mkdir -p ~/.claude/projects/-root/memory/memory/
mkdir -p ~/.claude/projects/-root/memory/index/

# MEMORY.md básico
cat > ~/.claude/projects/-root/memory/MEMORY.md << 'EOF'
# Memoria a Largo Plazo

## Preferencias
- (Añade preferencias aquí)

## Decisiones de diseño
- (Decisiones importantes)

## Hechos del proyecto
- (Información duradera)
EOF

# Diario de hoy
TODAY=$(date +%Y-%m-%d)
cat > ~/.claude/projects/-root/memory/memory/$TODAY.md << 'EOF'
# $(date +%Y-%m-%d)

## Sesión actual
- Empezando con Memoria Paraguay
EOF
```

### 4. Indexar por primera vez

```bash
python ~/.claude/plugins/memoria-paraguay/scripts/memoria_index.py
```

## Uso

### Comandos básicos

```bash
# Indexar memoria (después de cambios)
python scripts/memoria_index.py

# Buscar información
python scripts/memoria_search.py "tu consulta"

# Ver estado del sistema
python scripts/memoria_status.py
```

### Integración con Claude Code

La skill `memoria-paraguay` se activa automáticamente cuando detecta:

- "memoria paraguay"
- "búsqueda vectorial"
- "memoria semántica"
- "embeddings"
- "recordar similar"
- "buscar por significado"
- "OpenClaw memory"
- "compactación"
- "memory flush"

### Ejemplos de uso desde Claude

```bash
# Al inicio de sesión: leer memoria reciente
cat ~/.claude/projects/-root/memory/MEMORY.md
find ~/.claude/projects/-root/memory/memory/ -name "*.md" -mtime -2 -exec cat {} \;

# Durante sesión: escribir notas
echo "- Implementado endpoint POST /api/users" >> ~/.claude/projects/-root/memory/memory/$(date +%Y-%m-%d).md

# Antes de decisiones: buscar precedentes
python scripts/memoria_search.py "autenticación JWT"

# Pre‑compactación: memory flush
echo "## Resumen pre‑compactación $(date)" >> ~/.claude/projects/-root/memory/MEMORY.md
echo "- Decidido usar Redis para cache" >> ~/.claude/projects/-root/memory/MEMORY.md
python scripts/memoria_index.py
```

## Estructura del proyecto

```
memoria-paraguay/
├── .claude-plugin/
│   └── plugin.json              # Configuración del plugin
├── skills/
│   └── memoria-paraguay/
│       └── SKILL.md             # Documentación de la skill
├── scripts/
│   ├── memoria_index.py         # Indexación de memoria
│   ├── memoria_search.py        # Búsqueda híbrida
│   ├── memoria_status.py        # Estado del sistema
│   ├── setup.py                 # Configuración
│   └── README.md                # Documentación de scripts
├── .gitignore                   # Archivos ignorados
└── README.md                    # Este archivo
```

## Configuración avanzada

### Modelos de embeddings

Edita `MODEL_NAME` en los scripts:
- `all-MiniLM-L6-v2` (384D, rápido, buen equilibrio) - **predeterminado**
- `paraphrase-MiniLM-L3-v2` (384D, más rápido)
- `all-mpnet-base-v2` (768D, mejor calidad)

### Directorios personalizados

Cambia `MEMORY_DIR` en los scripts si tu proyecto tiene otra ruta.

### Indexación programada

```bash
# Cron cada hora
0 * * * * cd /ruta/a/memoria-paraguay/scripts && python memoria_index.py >/dev/null 2>&1
```

## Solución de problemas

### "ModuleNotFoundError: No module named 'sentence_transformers'"
```bash
pip install sentence-transformers
```

### "Database not found"
```bash
python scripts/memoria_index.py
```

### Resultados irrelevantes
- Usa `--type semantic` para búsqueda por significado
- Ajusta `--semantic-weight` y `--text-weight`
- Reindexa después de cambios grandes

### Modelo lento en primera ejecución
Se descarga automáticamente (~80 MB). La segunda ejecución será rápida.

## Comparación con OpenClaw

| Característica | OpenClaw | Memoria Paraguay |
|----------------|----------|------------------|
| Embeddings | Múltiples proveedores (local, OpenAI, Gemini) | Solo local (sentence-transformers) |
| Búsqueda | Híbrida BM25 + vectores + reranking | Híbrida FTS5 + vectores |
| Almacenamiento | SQLite con sqlite‑vec | SQLite con FTS5 |
| Configuración | Compleja (YAML, plugins) | Simple (scripts Python) |
| Integración | Herramientas nativas | Scripts + Bash |
| Memory flush | Automático pre‑compaction | Manual (recomendado) |

## Nombre "Paraguay"

Paraguay es conocido por su algodón que retiene agua excepcionalmente. Memoria Paraguay retiene conocimientos de manera similar.

## Licencia

Uso libre. Inspirado en OpenClaw (MIT).

## Recursos

- OpenClaw original: https://github.com/openclaw/openclaw
- Sentence‑Transformers: https://www.sbert.net/
- Documentación de scripts: [scripts/README.md](scripts/README.md)