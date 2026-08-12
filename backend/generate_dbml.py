"""
Genera el esquema de la base de datos en formato DBML
para visualizarlo en editores web como dbdiagram.io.

Uso:
    python generate_dbml.py
    python generate_dbml.py -o schema.dbml

Luego pega el contenido del archivo .dbml en https://dbdiagram.io
o en https://dbml.dbdiagram.io
"""
import argparse
import enum
import importlib.util
import os
import sys
from sqlalchemy import Enum

def get_models_module():
    here = os.path.dirname(os.path.abspath(__file__))
    if here not in sys.path:
        sys.path.insert(0, here)
    spec = importlib.util.spec_from_file_location("models", os.path.join(here, "models.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def get_table_comment(model):
    doc = getattr(model, "__doc__", "") or ""
    return doc.strip() or None


def get_columns_sqlite(engine):
    """Columnas reales de la BD SQLite: nombre, tipo, pk, not null, default, pk_order."""
    insp = inspect(engine)
    return insp.get_columns


def column_type_info(column):
    if isinstance(column.type, Enum):
        if column.type.enums:
            values = ", ".join(str(e) for e in column.type.enums)
            return f"enum({values})"
        return "string"
    return str(column.type)


def format_default(default):
    if default is None:
        return None
    if isinstance(default, bool):
        return str(default).lower()
    if isinstance(default, enum.Enum):
        return f"'{default.value}'"
    if isinstance(default, (int, float)):
        return str(default)
    return f"'{default}'"


def build_dbml(models_module):
    tables = [
        (name, table)
        for name, table in vars(models_module).items()
        if hasattr(table, "__tablename__") and hasattr(table, "__table__")
    ]
    tablename_to_model = {table.__tablename__: name for name, table in tables}

    lines = []

    for name, table in tables:
        lines.append(f"Table {name} {{")

        for col in table.__table__.columns:
            col_str = f"  {col.name} {column_type_info(col)}"

            flags = []
            if col.primary_key:
                flags.append("primary key")
            if col.unique:
                flags.append("unique")
            if not col.nullable:
                flags.append("not null")

            default_obj = col.default
            if default_obj is not None and not getattr(default_obj, "is_callable", False):
                default = format_default(default_obj.arg)
                if default is not None:
                    flags.append(f"default: {default}")

            if flags:
                col_str += " [" + ", ".join(flags) + "]"
            if col.comment:
                col_str += f" // {col.comment}"

            lines.append(col_str)

        doc = get_table_comment(table)
        if doc:
            lines.append(f"  // {doc}")
        lines.append("}")
        lines.append("")

    for name, table in tables:
        for col in table.__table__.columns:
            if not col.foreign_keys:
                continue
            fk = next(iter(col.foreign_keys))
            target_table, target_col = fk.target_fullname.split(".")
            target_model = tablename_to_model.get(target_table, target_table)
            lines.append(f"Ref: {name}.{col.name} > {target_model}.{target_col}")

    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description="Genera el esquema en formato DBML")
    parser.add_argument("-o", "--output", default="schema.dbml", help="Archivo de salida")
    args = parser.parse_args()

    models_module = get_models_module()
    dbml = build_dbml(models_module)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(dbml)

    print(f"Esquema generado en: {args.output}")
    print("-" * 60)
    print(dbml)


if __name__ == "__main__":
    main()
