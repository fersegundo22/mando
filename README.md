# Mando

Gestor amigable de **servicios systemd** en la terminal, pensado para que
cualquier persona (sobre todo quien recién llega a Linux) pueda iniciar,
detener y activar servicios sin pelear con `systemctl`, y entendiendo **en
español** qué hace cada uno.

> Interfaz en español por defecto, pero preparada para varios idiomas
> (detecta el idioma del sistema o se fuerza con `--lang`).

## ¿Qué hace?

- Lista todos los servicios con su **estado** (activo / detenido / fallido)
  y si **arrancan con el sistema**.
- Los explica en **lenguaje claro** (no en jerga técnica).
- Te deja **iniciar, detener, reiniciar, activar y desactivar** servicios.
- Muestra los **registros** (`journalctl`) de cada servicio.
- **Avisa** antes de tocar servicios críticos para que no rompas tu sistema.

## Instalación

```bash
git clone https://github.com/fersegundo22/mando.git
cd mando
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
```

## Uso

```bash
# Las acciones (iniciar/detener/activar) requieren permisos de root:
sudo mando

# Forzar idioma inglés:
mando --lang en
```

### Atajos de teclado

| Tecla | Acción |
|-------|--------|
| `s` | Iniciar servicio |
| `x` | Detener servicio |
| `r` | Reiniciar servicio |
| `e` | Activar al inicio |
| `d` | Desactivar del inicio |
| `l` | Ver registros (logs) |
| `f` | Cambiar filtro (todos/activos/detenidos/fallidos) |
| `Ctrl+R` | Refrescar la lista |
| `q` | Salir |

## Contribuir

¿Conoces un servicio que no aparece bien explicado? ¡Añádelo! Las
descripciones viven en `mando/data/es.yaml` (y `en.yaml`):

```yaml
services:
  mi-servicio.service:
    desc: "Explicación sencilla de qué hace."
    critico: false   # true si NO se debe detener/desactivar
```

Abre un *pull request* y listo. Así la herramienta mejora con la comunidad.

## Licencia

MIT
