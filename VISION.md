# Qué hay que hacer — Grupo 02

## La idea

Vamos a programar el **backend de un sistema de citas médicas** (lo que ya diseñamos en la SRS y el SDD).
Cada uno programa **su parte** y la sube a **GitHub**. Todos tenemos que tener commits y tareas, porque eso es lo que nos califican.

---

## Tecnologías

| Para qué | Qué usamos |
|---|---|
| Lenguaje | **Python 3.11+** |
| Framework del backend | **FastAPI** |
| Servidor | **Uvicorn** |
| Base de datos | **PostgreSQL en la nube con Neon** (gratis) |
| Conectar Python con la BD (ORM) | **SQLAlchemy** + `psycopg2-binary` |
| Validar datos | **Pydantic** |
| Documentación de la API | **Swagger / OpenAPI** (sale solo en `/docs`) |
| Login y seguridad | **JWT** (`python-jose`) + contraseñas con **bcrypt** (`passlib`) |
| PDFs (certificado y reportes) | **ReportLab** |
| Excel (libro diario, opcional) | **openpyxl** |
| Pruebas | **pytest** + **httpx** |
| Control de versiones | **Git** + **GitHub** (issues, ramas y Pull Requests) |

Todo se instala con `pip install -r requirements.txt`.

---

## Configurar la base de datos

Usamos **una sola base PostgreSQL en la nube con Neon (plan gratis, sin tarjeta)**. Es la misma base para los 5, así que no se instala nada.

### Se hace una sola vez (Nicole)

1. Crear una cuenta en https://neon.com
2. Crear un proyecto llamado `citas-medicas`.
3. Copiar la **connection string**, que se ve así:
   `postgresql://usuario:clave@host.neon.tech/neondb?sslmode=require`
4. Pasarla al grupo **por privado** (WhatsApp o Discord). **Nunca se sube a GitHub.**
5. Subir al repo: `.env.example`, `app/core/database.py`, `reset_db.py` y `seed.py`.

### Lo que hace cada uno después de clonar

```bash
cp .env.example .env              # crear el archivo de variables
# pegar la connection string en DATABASE_URL dentro de .env
python -m venv .venv
source .venv/bin/activate         # en Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload     # arranca y crea las tablas
```
Luego se abre **http://localhost:8000/docs** y ahí están todos los endpoints.

### Archivos de la base (los deja la base del proyecto)

**`.env.example`**
```
DATABASE_URL=postgresql://USUARIO:CLAVE@HOST/neondb?sslmode=require
SECRET_KEY=cambia-esto-por-algo-largo
ACCESS_TOKEN_EXPIRE_MINUTES=60
IVA_RATE=0.15
```

**`app/core/database.py`** — crea el `engine` con `pool_pre_ping=True` (necesario porque Neon se duerme), `SessionLocal`, `Base`, `get_db()` y `init_models()`.

**`reset_db.py`** — borra y vuelve a crear todas las tablas.

### Reglas porque la base es compartida

- **`.env` nunca se sube a Git.** Solo `.env.example`.
- **Cambiar una columna en un modelo no modifica la tabla que ya existe** (`create_all` solo crea tablas nuevas). Si alguien cambia un modelo, avisa al grupo y se corre `python reset_db.py`. **Ese comando borra los datos de todos**, por eso se avisa antes.
- **El `models.py` de cada módulo tiene que estar importado en `init_models()`**. Si no, esa tabla no se crea. La base ya deja los imports de todos los módulos.
- Para los datos de prueba, usar cédulas y nombres fáciles de reconocer, porque todos ven los mismos datos.
- Neon se duerme a los 5 minutos sin uso. La primera petición después de eso puede tardar unos segundos. Es normal.
- Hace falta internet para trabajar.

---

## Cómo se arma cada módulo

Cada módulo es una carpeta con 5 archivos. Siempre el mismo orden:

| Archivo | Para qué sirve | Ejemplo en Citas |
|---|---|---|
| `models.py` | La tabla de la base de datos | La tabla `cita` |
| `schemas.py` | Los datos que entran y salen | Qué se manda para crear una cita |
| `repository.py` | Hablar con la base de datos (guardar, buscar) | Buscar citas de un médico |
| `service.py` | **Las reglas** | "No agendar dos citas a la misma hora" |
| `controller.py` | **Los endpoints (las URLs)** | `POST /citas` |

**Lo más importante:** el controller llama al service, y el service llama al repository. **Nunca se salta uno.** Las reglas van en el service.

**Los endpoints se escriben en el `controller.py` del módulo.** Cada `controller.py` empieza así, y los endpoints cuelgan de ese `router`:
```python
router = APIRouter(prefix="/citas", tags=["Citas"])

@router.post("", summary="Agendar una cita")
def agendar(datos: CitaCreate, ...):
    ...
```

---

## Quién hace qué

Cada persona tiene abajo **sus endpoints exactos** y el archivo donde van. Lo que no está en su lista no le corresponde.

### Nicole — Base + Configuración + Pacientes (REQ-01 y REQ-02)

**Es lo primero que se hace.** Se sube la base (carpetas, BD, `main.py`, issues) y se avisa al grupo. Mientras tanto, el resto va escribiendo su `models.py` y `schemas.py`.

**Tareas:**
- Crear el repo en GitHub, agregarnos a todos y crear los 9 issues.
- Crear la base en Neon y todo lo de la sección "Configurar la base de datos" de arriba (`database.py`, `reset_db.py`, `.env.example`).
- Excepciones de negocio comunes (404, 409, 422) y el login con JWT.
- Configuración: usuarios, perfiles (roles) y plan de cuentas.
- Pacientes: registrar con los datos de otra persona para facturar, si hace falta. **Regla clave:** la cédula no se repite.
- Citas, Consultas y Cobros dependen de la tabla `paciente`, así que su `models.py` se sube primero.

**Carpetas:** `app/core/`, `app/modules/configuracion/`, `app/modules/pacientes/`
**Tablas:** usuario, perfil, permiso, perfil_permiso, plan_cuenta, paciente, datos_facturacion_tercero

**Endpoints — van en `configuracion/controller.py`:**

| Método | Ruta | Qué hace |
|---|---|---|
| POST | `/auth/login` | Usuario y contraseña → devuelve el token |
| GET | `/usuarios` | Listar usuarios |
| POST | `/usuarios` | Crear usuario |
| GET | `/usuarios/{id}` | Ver un usuario |
| PUT | `/usuarios/{id}` | Modificar usuario |
| PATCH | `/usuarios/{id}/estado` | Activar o desactivar |
| PUT | `/usuarios/{id}/perfil` | Asignarle un rol |
| GET | `/perfiles` | Listar perfiles |
| POST | `/perfiles` | Crear perfil |
| PUT | `/perfiles/{id}/permisos` | Asignar permisos a un perfil |
| GET | `/permisos` | Listar permisos |
| POST | `/permisos` | Crear permiso |
| GET | `/plan-cuentas` | Listar cuentas contables |
| POST | `/plan-cuentas` | Crear cuenta |
| PUT | `/plan-cuentas/{id}` | Modificar cuenta |

**Endpoints — van en `pacientes/controller.py`:**

| Método | Ruta | Qué hace |
|---|---|---|
| POST | `/pacientes` | Crear paciente (con facturación de tercero opcional) |
| GET | `/pacientes` | Listar (`?cedula=` o `?apellidos=` para buscar) |
| GET | `/pacientes/{id}` | Ver un paciente |
| PUT | `/pacientes/{id}` | Modificar paciente |

---

### Andy — Citas (REQ-04 y REQ-05)

**Tareas:**
- Agendar, cambiar y cancelar citas.
- **Regla clave:** si el médico ya tiene una cita a esa hora, no deja agendar y responde error 409.
- Un endpoint **público** donde pones la cédula y te devuelve las citas (atendidas, canceladas y pendientes). Solo eso, nada de datos médicos ni de plata.

**Carpeta:** `app/modules/citas/`
**Tabla:** cita

**Endpoints — van en `citas/controller.py`:**

| Método | Ruta | Qué hace |
|---|---|---|
| POST | `/citas` | Agendar cita (revisa el cruce de horario) |
| GET | `/citas` | Listar (`?colaborador_id=`, `?fecha=`, `?estado=`) |
| GET | `/citas/{id}` | Ver una cita |
| PUT | `/citas/{id}` | Reprogramar (revisa el cruce otra vez) |
| POST | `/citas/{id}/cancelar` | Cancelar (se manda el `motivo`) |
| POST | `/citas/{id}/atender` | Marcar como atendida |
| **GET** | **`/public/citas/{cedula}`** | **Servicio web para el paciente. Sin login.** |

El de `/public/...` va en un **segundo router** dentro del mismo archivo: `public_router = APIRouter(prefix="/public", tags=["Público"])`. Devuelve solo fecha, estado, médico y especialidad.

---

### José — Colaboradores + Reportes (REQ-03 y REQ-09)

**Tareas:**
- Registrar médicos con su especialidad y sus horarios.
- **Regla clave:** la cédula no se repite y los horarios de un médico no se pueden cruzar.
- Citas depende de las tablas de colaboradores, así que su `models.py` se sube primero.
- **Reportes en PDF:** historia clínica de un paciente, libro diario y resumen de comprobantes por rango de fechas. Esta parte va al final, cuando ya existan consultas y cobros.

**Carpetas:** `app/modules/colaboradores/`, `app/modules/reportes/`
**Tablas:** colaborador, especialidad, horario (los reportes no tienen tablas, solo leen)

**Endpoints — van en `colaboradores/controller.py`:**

| Método | Ruta | Qué hace |
|---|---|---|
| GET | `/especialidades` | Listar especialidades |
| POST | `/especialidades` | Crear especialidad |
| POST | `/colaboradores` | Crear médico o colaborador |
| GET | `/colaboradores` | Listar (`?tipo=MEDICO`, `?especialidad_id=`) |
| GET | `/colaboradores/{id}` | Ver uno |
| PUT | `/colaboradores/{id}` | Modificar |
| POST | `/colaboradores/{id}/horarios` | Agregar horario de atención |
| GET | `/colaboradores/{id}/horarios` | Listar sus horarios |
| DELETE | `/horarios/{id}` | Eliminar un horario |

**Endpoints — van en `reportes/controller.py`:**

| Método | Ruta | Qué hace |
|---|---|---|
| GET | `/reportes/historia-clinica/{paciente_id}` | PDF con toda la evolución del paciente |
| GET | `/reportes/libro-diario?desde=&hasta=` | PDF/Excel del libro diario con totales Debe/Haber |
| GET | `/reportes/comprobantes?desde=&hasta=` | Resumen de comprobantes en un rango de fechas |

---

### Kenneth — Consultas y Certificados (REQ-06 y REQ-07)

**Tareas:**
- El médico registra síntomas, diagnóstico, recetas y órdenes de examen.
- Al finalizar la consulta, **ya no se puede editar nada** (error 409).
- Generar el certificado médico en **PDF**.

**Carpetas:** `app/modules/consultas/`, `app/modules/certificados/`
**Tablas:** historia_clinica, consulta, prescripcion, orden_examen, certificado

**Endpoints — van en `consultas/controller.py`:**

| Método | Ruta | Qué hace |
|---|---|---|
| POST | `/consultas` | Iniciar consulta desde una cita (se manda `cita_id`) |
| GET | `/consultas/{id}` | Ver consulta con sus recetas y órdenes |
| PUT | `/consultas/{id}` | Guardar síntomas, diagnóstico y tratamiento |
| POST | `/consultas/{id}/prescripciones` | Agregar una receta |
| POST | `/consultas/{id}/ordenes-examen` | Agregar una orden de examen |
| POST | `/consultas/{id}/finalizar` | Cerrar y bloquear la consulta |
| GET | `/pacientes/{id}/historia-clinica` | Historia clínica del paciente |

**Endpoints — van en `certificados/controller.py`:**

| Método | Ruta | Qué hace |
|---|---|---|
| POST | `/consultas/{id}/certificados` | Genera el certificado y **responde un PDF** |
| GET | `/certificados/{id}` | Descarga de nuevo un certificado ya emitido |

---

### Sebas — Ingresos y Egresos (REQ-08)

**Tareas:**
- Abrir y cerrar caja, emitir el comprobante de cobro y actualizar el saldo.
- Registrar egresos.
- **Regla clave:** al cobrar todo se guarda junto (comprobante, caja y contabilidad). Si algo falla, no se guarda nada. En la contabilidad el Debe tiene que ser igual al Haber.
- Es el módulo con más tablas (6), por eso es el único que tiene.

**Carpeta:** `app/modules/finanzas/`
**Tablas:** caja, movimiento_caja, comprobante, detalle_comprobante, asiento_contable, partida

**Endpoints — van en `finanzas/controller.py`:**

| Método | Ruta | Qué hace |
|---|---|---|
| POST | `/cajas/abrir` | Abrir caja (se manda `saldo_inicial`) |
| POST | `/cajas/{id}/cerrar` | Cerrar el turno |
| GET | `/cajas/{id}` | Ver el saldo actual |
| GET | `/cajas/{id}/movimientos` | Diario de caja |
| POST | `/comprobantes` | **Emitir comprobante** (guarda todo junto) |
| GET | `/comprobantes` | Listar (`?desde=&hasta=`) |
| GET | `/comprobantes/{id}` | Ver un comprobante con sus líneas |
| POST | `/egresos` | Registrar un egreso |

---

## Para que no nos pisemos

- Cada uno edita solo su carpeta y los endpoints de su lista.
- `main.py` no se toca: la base ya deja todo registrado.
- Si hace falta algo de otro módulo, se llama a su **service**, no a su repository.
- Si una parte todavía no está subida, se insertan filas de prueba a mano en la base local y se continúa.

---

## Cómo trabajamos en Git

1. Clonar el repo: `git clone <link>`
2. Crear una rama por módulo: `git checkout -b feature/tu-modulo`
3. Programar y hacer commits seguido: `git commit -m "feat: agendar cita (REQ-04)"`
4. Subir: `git push origin feature/tu-modulo`
5. Abrir un **Pull Request** en GitHub. Otro compañero lo revisa antes de unirlo.

**Reglas:**
- Nadie sube directo a `main`.
- Configurar nombre y correo de cada uno para que los commits salgan a su nombre:
  `git config user.name "Tu Nombre"` y `git config user.email "tu-correo-de-github"`

---

## Si usas IA

Anota **en ese momento**: qué herramienta usaste, qué le pediste, qué te respondió y qué tuviste que corregir. Eso va en el Anexo del Word. Si no lo declaramos, cuenta como deshonestidad académica.

## Qué se entrega

- El link del repositorio.
- El PDF `T02_03_Grupo02_Apellido1Nombre1.pdf`.
- **Cada uno lo sube por su cuenta** al AVAC.