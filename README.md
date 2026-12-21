# Backend de citas médicas — Grupo 02

Backend para el sistema de gestión de citas médicas. La base compartida es PostgreSQL en Neon.

## Preparación local

1. Instala Python 3.11 o superior.
2. Crea y activa un entorno virtual:

   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

3. Instala dependencias: `pip install -r requirements.txt`.
4. Copia `.env.example` a `.env` y coloca la connection string de Neon. No subas `.env` a GitHub.
5. Inicia el servidor: `uvicorn app.main:app --reload`.
6. Abre `http://localhost:8000/docs`.

Para ejecutar las pruebas: `pytest`.

La base es compartida. No ejecutes `reset_db.py` ni borres tablas sin coordinarlo con todo el grupo.

## Organización

Cada módulo usa `models.py`, `schemas.py`, `repository.py`, `service.py` y `controller.py`. El flujo es controller → service → repository → base de datos. Consulta `VISION.md` y `DISENO_BACKEND.md`; las columnas deben seguir el diagrama ER del SDD.
