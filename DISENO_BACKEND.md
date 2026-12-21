# Diseño del Backend — Citas Médicas (Grupo 02)

Esto resume **cómo está armado el código**. Todo sale del SDD que ya hicimos.

## Tecnología

| Para qué | Qué usamos |
|---|---|
| Lenguaje | Python 3.11+ |
| Framework | FastAPI + Uvicorn |
| Base de datos | PostgreSQL en la nube (Neon, plan gratis) |
| ORM | SQLAlchemy + psycopg2-binary |
| Validación | Pydantic |
| Documentación | Swagger / OpenAPI en `/docs` |
| Login | JWT (python-jose) + bcrypt (passlib) |
| PDF y Excel | ReportLab y openpyxl |
| Pruebas | pytest + httpx |
| Versiones | Git + GitHub |

## Capas

```
Controller  →  Service  →  Repository  →  Base de datos
(la URL)       (las reglas)  (guarda/busca)   (Model = la tabla)
```

- **Controller:** recibe la petición y responde. No tiene reglas.
- **Service:** aquí van las reglas del negocio.
- **Repository:** el único que habla con la base de datos.
- **Model:** la clase que representa cada tabla.

Nunca se salta una capa. Si Citas necesita un paciente, le pide al `PacienteService`, no a su repository.

## Carpetas

```
app/
├── main.py
├── core/                  (conexión a BD, seguridad, errores)
└── modules/
    ├── configuracion/     Nicole
    ├── pacientes/         Nicole
    ├── colaboradores/     José
    ├── citas/             Andy
    ├── consultas/         Kenneth
    ├── certificados/      Kenneth
    ├── finanzas/          Sebas
    └── reportes/          José
```
Cada módulo tiene: `models.py`, `schemas.py`, `repository.py`, `service.py`, `controller.py`.

## Tablas (22)

| Módulo | Tablas |
|---|---|
| Configuración | usuario, perfil, permiso, perfil_permiso, plan_cuenta |
| Pacientes | paciente, datos_facturacion_tercero |
| Colaboradores | colaborador, especialidad, horario |
| Citas | cita |
| Consultas | historia_clinica, consulta, prescripcion, orden_examen |
| Certificados | certificado |
| Finanzas | caja, movimiento_caja, comprobante, detalle_comprobante, asiento_contable, partida |

Las columnas exactas están en el **diagrama ER del SDD**. Si algo no coincide, manda el SDD.

## Base de datos

- PostgreSQL en la nube con **Neon** (plan gratis). Una sola base compartida por el grupo.
- La conexión se lee de `.env` (`DATABASE_URL`). Se sube `.env.example`, **nunca** `.env`.
- El `engine` usa `pool_pre_ping=True` porque Neon se duerme tras 5 minutos sin uso.
- Las 22 tablas se crean solas al arrancar con `Base.metadata.create_all()`.
- Todos los `models.py` se importan en `init_models()` de `core/database.py`.
- Si cambia la estructura de un modelo, se avisa al grupo y se corre `python reset_db.py` (borra los datos de todos).

## Endpoints

Cada módulo define su `router` en su `controller.py`, y `main.py` ya los tiene todos registrados. El detalle de cada ruta, con su responsable, está en `VISION.md`. Resumen:

| Módulo | Responsable | Rutas |
|---|---|---|
| Login | Nicole | `/auth/login` |
| Usuarios y roles | Nicole | `/usuarios`, `/perfiles`, `/permisos`, `/plan-cuentas` |
| Pacientes | Nicole | `/pacientes` |
| Médicos | José | `/colaboradores`, `/especialidades`, `/horarios` |
| Reportes | José | `/reportes/historia-clinica/{id}`, `/reportes/libro-diario`, `/reportes/comprobantes` |
| Citas | Andy | `/citas`, `/citas/{id}/cancelar`, `/citas/{id}/atender` |
| **Consulta pública** | Andy | **`GET /public/citas/{cedula}`** (sin login) |
| Consultas | Kenneth | `/consultas`, `/consultas/{id}/finalizar`, `/pacientes/{id}/historia-clinica` |
| Certificados | Kenneth | `POST /consultas/{id}/certificados` (devuelve PDF), `/certificados/{id}` |
| Cobros | Sebas | `/cajas/abrir`, `/cajas/{id}/cerrar`, `/comprobantes`, `/egresos` |

## Reglas importantes

1. **Citas:** un médico no puede tener dos citas que se crucen. Si pasa, error 409.
2. **Pacientes y médicos:** la cédula no se repite.
3. **Horarios:** los de un mismo médico no se cruzan.
4. **Consulta finalizada:** ya no se puede editar (decisión D3).
5. **Cobro:** comprobante, caja y asiento contable se guardan **juntos**. Si algo falla, no se guarda nada (decisión D1).
6. **Contabilidad:** Debe = Haber siempre.
7. **Servicio público de citas:** solo devuelve fecha, estado, médico y especialidad. Nada clínico ni de dinero (decisión D2).

## Estados

- **Cita:** PENDIENTE → ATENDIDA o CANCELADA
- **Consulta:** EN_CURSO → FINALIZADA

## Pendiente de decidir entre todos

El SDD dice que la consulta se abre desde una cita `ATENDIDA`, pero la cita pasa a atendida con `marcarAtendida()`. **Propuesta:** al iniciar la consulta, la cita se marca como atendida automáticamente.

## Errores

Cuando algo no se cumple, el service lanza un error y la API responde con el código correcto:
- 404 no existe
- 409 conflicto (horario cruzado, cédula repetida, consulta ya cerrada)
- 422 datos inválidos
- 401 / 403 sin login o sin permiso

## Cómo levantarlo

```bash
cp .env.example .env   # pegar la connection string de Neon
pip install -r requirements.txt
uvicorn app.main:app --reload
```
Swagger: http://localhost:8000/docs