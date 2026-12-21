"""Recrea el esquema compartido. Exige una confirmación explícita porque borra todos los datos."""
import argparse

from app.core.database import Base, engine, init_models


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--confirm-shared-data-loss",
        action="store_true",
        help="Confirma que todo el grupo autorizó borrar los datos de la base configurada",
    )
    args = parser.parse_args()
    if not args.confirm_shared_data_loss:
        parser.error("Operación cancelada. Coordina con el grupo y agrega --confirm-shared-data-loss")
    init_models()
    Base.metadata.drop_all(bind=engine)
    init_models()


if __name__ == "__main__":
    main()
