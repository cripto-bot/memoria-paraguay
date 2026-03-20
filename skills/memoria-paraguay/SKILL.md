---
name: memoria-paraguay
description: Esta skill debe usarse cuando se necesita memoria vectorial y semántica como OpenClaw. Activa con "memoria paraguay", "búsqueda vectorial", "memoria semántica", "embeddings", "recordar similar", "buscar por significado", "OpenClaw memory", "vectorial", "semántica", "compactación", "memory flush".
version: 1.0.0
---

# Memoria Paraguay

Sistema de memoria vectorial y semántica inspirado en OpenClaw, adaptado para Claude Code. Implementa búsqueda por similitud semántica sobre archivos de memoria Markdown con scripts Python listos para usar.

## ¿Qué es Memoria Paraguay?

Memoria Paraguay replica el núcleo de memoria de OpenClaw pero simplificado para Claude Code:

- **Memoria en Markdown**: MEMORY.md (largo plazo) + memory/YYYY-MM-DD.md (diarios).
- **Embeddings vectoriales locales**: Usa `sentence-transformers` (sin API keys).
- **Índice SQLite**: Almacena embeddings con búsqueda FTS5.
- **Búsqueda híbrida**: Combina búsqueda textual (FTS) y vectorial (similitud coseno).
- **Scripts listos**: Python scripts incluidos en este plugin.

## Cuándo usar esta skill

- Cuando el usuario pida "memoria paraguay" o "búsqueda vectorial".
- Cuando necesites encontrar información pasada aunque no recuerdes las palabras exactas.
- Cuando quieras configurar un sistema de memoria semántica local.
- Cuando trabajes en proyectos largos que requieran recordar contexto complejo.
- Cuando hables de "embeddings", "vectores", "similitud semántica".
- Cuando la conversación se alargue y necesites "memory flush" antes de la compactación.

## Instalación rápida

### 1. Instalar dependencias
```bash
pip install sentence-transformers numpy
```

### 2. Crear estructura de memoria
```bash
# Directorio de memoria de Claude Code
mkdir -p ~/.claude/projects/-root/memory/
mkdir -p ~/.claude/projects/-root/memory/memory/
mkdir -p ~/.claude/projects/-root/memory/index/

# MEMORY.md básico
cat > ~/.claude/projects/-root/memory/MEMORY.md << 'EOF'
# Memoria a Largo Plazo

## Preferencias
- Siempre usar bun para Node.js (confirmado 2026-03-20)

## Decisiones de diseño
- (Añade tus decisiones aquí)

## Hechos del proyecto
- (Información importante)
EOF

# Diario de hoy
TODAY=$(date +%Y-%m-%d)
cat > ~/.claude/projects/-root/memory/memory/$TODAY.md << 'EOF'
# $(date +%Y-%m-%d)

## Sesión actual
- Empezando con Memoria Paraguay
EOF
```

### 3. Indexar por primera vez
```bash
python /root/memoria-paraguay/scripts/memoria_index.py
```

## Uso diario

### Escribir en la memoria
```markdown
# En MEMORY.md (largo plazo)
- Decisiones de diseño importantes.
- Preferencias del usuario.
- Hechos duraderos.
- Patrones confirmados.

# En memory/YYYY-MM-DD.md (diario)
- Notas de sesión.
- Contexto de trabajo.
- Próximos pasos.
- Enlaces a archivos.
```

### Indexar cambios
```bash
# Indexar nuevos contenidos
python /root/memoria-paraguay/scripts/memoria_index.py
```

### Buscar en la memoria
```bash
# Búsqueda híbrida (predeterminada)
python /root/memoria-paraguay/scripts/memoria_search.py "consulta"

# Solo texto (palabras exactas)
python /root/memoria-paraguay/scripts/memoria_search.py --type text "palabra"

# Solo semántica (significado similar)
python /root/memoria-paraguay/scripts/memoria_search.py --type semantic "concepto"

# Más opciones
python /root/memoria-paraguay/scripts/memoria_search.py --help
```

### Ver estado
```bash
python /root/memoria-paraguay/scripts/memoria_status.py
```

## Integración con Claude Code

### Desde Claude (recomendado)
Cuando trabajes en un proyecto, usa estos comandos Bash:

```bash
# Al inicio de sesión: leer memoria reciente
cat ~/.claude/projects/-root/memory/MEMORY.md
find ~/.claude/projects/-root/memory/memory/ -name "*.md" -mtime -2 -exec cat {} \;

# Durante sesión: escribir notas
echo "- Implementado endpoint POST /api/users" >> ~/.claude/projects/-root/memory/memory/$(date +%Y-%m-%d).md

# Antes de decisiones: buscar precedentes
python /root/memoria-paraguay/scripts/memoria_search.py "autenticación JWT"

# Pre‑compactación: memory flush
echo "## Resumen pre‑compactación $(date)" >> ~/.claude/projects/-root/memory/MEMORY.md
echo "- Decidido usar Redis para cache" >> ~/.claude/projects/-root/memory/MEMORY.md
python /root/memoria-paraguay/scripts/memoria_index.py
```

### Ejemplos prácticos

#### Ejemplo 1: Recordar preferencia
Usuario: "¿Habíamos decidido usar TypeScript o JavaScript?"

```bash
python /root/memoria-paraguay/scripts/memoria_search.py "TypeScript JavaScript"
```

#### Ejemplo 2: Memory flush automático
Cuando `/context` muestre poco espacio restante:

```markdown
# En MEMORY.md
## Resumen $(date +%Y-%m-%d %H:%M)
- Implementada autenticación OAuth2
- Decidida estructura de componentes React
- Bug solucionado: race condition en API

# Luego indexar
python /root/memoria-paraguay/scripts/memoria_index.py
```

#### Ejemplo 3: Búsqueda semántica
Usuario: "¿Qué hablamos sobre bases de datos?"

La búsqueda encontrará "PostgreSQL", "SQLite", "schema", "migraciones" aunque no digas esas palabras exactas.

## Configuración avanzada

### Modelos de embeddings
Edita `MODEL_NAME` en los scripts:
- `all-MiniLM-L6-v2` (384D, rápido, buen equilibrio)
- `paraphrase-MiniLM-L3-v2` (384D, más rápido)
- `all-mpnet-base-v2` (768D, mejor calidad)

### Directorios personalizados
Cambia `MEMORY_DIR` en los scripts si tu proyecto tiene otra ruta.

### Indexación programada
```bash
# Cron cada hora
0 * * * * cd /root/memoria-paraguay/scripts && python memoria_index.py >/dev/null 2>&1
```

## Arquitectura técnica

```
~/.claude/projects/-root/memory/
├── MEMORY.md                          # Memoria a largo plazo
├── memory/                            # Diarios
│   ├── 2026-03-19.md
│   └── 2026-03-20.md
├── index/
│   └── memoria.db                     # SQLite con embeddings
└── (scripts en /root/memoria-paraguay/scripts/)
```

**Flujo de indexación:**
1. Extraer texto de archivos Markdown.
2. Dividir en chunks inteligentes (párrafos, secciones).
3. Generar embeddings con modelo local.
4. Almacener en SQLite con FTS5.

**Flujo de búsqueda:**
1. Embedding de consulta.
2. Búsqueda FTS (texto) y similitud coseno (vectorial).
3. Combinar resultados con pesos ajustables.
4. Presentar con citas (archivo: líneas).

## Comparación con OpenClaw

| Característica | OpenClaw | Memoria Paraguay |
|----------------|----------|------------------|
| Embeddings | Múltiples proveedores (local, OpenAI, Gemini) | Solo local (sentence-transformers) |
| Búsqueda | Híbrida BM25 + vectores + reranking | Híbrida FTS5 + vectores |
| Almacenamiento | SQLite con sqlite‑vec | SQLite con FTS5 |
| Configuración | Compleja (YAML, plugins) | Simple (scripts Python) |
| Integración | Herramientas nativas | Scripts + Bash |
| Memory flush | Automático pre‑compaction | Manual (recomendado) |

## Solución de problemas

### "ModuleNotFoundError: No module named 'sentence_transformers'"
```bash
pip install sentence-transformers
```

### "Database not found"
```bash
python /root/memoria-paraguay/scripts/memoria_index.py
```

### Resultados irrelevantes
- Usa `--type semantic` para búsqueda por significado.
- Ajusta `--semantic-weight` y `--text-weight`.
- Reindexa después de cambios grandes.

### Modelo lento en primera ejecución
Se descarga automáticamente (~80 MB). La segunda ejecución será rápida.

## Consejos para Claude

1. **Activa esta skill** cuando veas palabras clave de memoria vectorial.
2. **Sugiere comandos** específicos (ej: "¿quieres que busque en la memoria?").
3. **Integra resultados** en respuestas: "Según la memoria, decidiste X".
4. **Promueve memory flush** cuando el contexto esté lleno.
5. **Usa citas**: "MEMORY.md#L12: 'Usar PostgreSQL para producción'".

## Nombre "Paraguay"

Paraguay es conocido por su algodón que retiene agua excepcionalmente. Memoria Paraguay retiene conocimientos de manera similar.

## Recursos

- Scripts: `/root/memoria-paraguay/scripts/`
- Documentación: `/root/memoria-paraguay/scripts/README.md`
- OpenClaw original: https://github.com/openclaw/openclaw
- Sentence‑Transformers: https://www.sbert.net/

---

*Inspirado en OpenClaw, adaptado para Claude Code. Listo para "open explore" y "open spec".*