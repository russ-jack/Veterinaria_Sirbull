#!/usr/bin/env python3
"""Script para asignar categorías, familias, marcas y códigos de barra faltantes a productos.
Uso: python backend/scripts/fix_products_catalog.py
"""
import sys
import os
from sqlalchemy.orm import Session

# Asegurar que el path del proyecto esté en sys.path
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from backend.database import SessionLocal
from backend import models


CLASIFICACION = [
    ("Alimento para Perros", ["dogchow", "dog", "croqueta", "pedigree", "raza", "labrador", "comida seca", "humeda", "sobres"]),
    ("Alimento para Gatos", ["gato", "whiskas", "cat"]),
    ("Golosinas y Snacks", ["snack", "premio", "bocadito", "galleta"]),
    ("Higiene y Aseo", ["champu", "jabon", "shampoo", "cepillo", "peine"]),
    ("Farmacia y Vacunas", ["vacuna", "antibiotico", "analgesico", "jeringa", "antipulgas", "garrapatas", "desparasitante", "amoxicilina"]),
    ("Juguetes", ["pelota", "hueso", "cuerda", "mordedor", "juguete"]),
    ("Accesorios", ["correa", "collar", "arnes", "cama", "manta", "colchon"]),
]

MARCAS = ["DogChow", "Purina", "Pro Plan", "Royal Canin", "Hill's", "Pedigree", "Whiskas", "Optimum", "NexGard", "Bravecto", "Advantage", "Kong"]


def slug_contains_any(text, keywords):
    t = (text or "").lower()
    return any(k in t for k in keywords)


def ensure_catalog_item(db: Session, Model, nombre):
    if not nombre:
        return None
    item = db.query(Model).filter(Model.nombre == nombre).first()
    if item:
        return item
    item = Model(nombre=nombre)
    db.add(item)
    db.flush()
    return item


def main():
    db = SessionLocal()
    try:
        productos = db.query(models.Producto).order_by(models.Producto.id).all()
        if not productos:
            print("No hay productos en la base de datos.")
            return

        existentes_codigos = {p.codigo_barra for p in productos if p.codigo_barra}

        updated = 0
        for p in productos:
            nombre = (p.nombre or "").lower()
            changed = False

            # Categoría / Familia
            if not p.categoria_id or not p.familia_id:
                cat_nombre = next((c for c, kws in CLASIFICACION if slug_contains_any(nombre, kws)), "Otros")
                cat = ensure_catalog_item(db, models.Categoria, cat_nombre)
                fam = ensure_catalog_item(db, models.Familia, cat_nombre)
                if cat and p.categoria_id != cat.id:
                    p.categoria_id = cat.id
                    changed = True
                if fam and p.familia_id != fam.id:
                    p.familia_id = fam.id
                    changed = True

            # Marca
            if not p.marca_id:
                marca_nombre = next((m for m in MARCAS if m.lower() in nombre), None)
                if marca_nombre:
                    mar = ensure_catalog_item(db, models.Marca, marca_nombre)
                    if mar and p.marca_id != mar.id:
                        p.marca_id = mar.id
                        changed = True

            # Código de barra
            if not p.codigo_barra or str(p.codigo_barra).strip() == "":
                candidate = None
                if p.sku:
                    candidate = f"BC-{p.sku}"
                else:
                    candidate = f"BC-{str(p.id).zfill(6)}"
                # evitar colisiones
                suf = 1
                base = candidate
                while candidate in existentes_codigos:
                    suf += 1
                    candidate = f"{base}-{suf}"
                p.codigo_barra = candidate
                existentes_codigos.add(candidate)
                changed = True

            if changed:
                updated += 1

        db.commit()
        print(f"Productos actualizados: {updated}")
    except Exception as e:
        db.rollback()
        print("Error:", e)
    finally:
        db.close()


if __name__ == '__main__':
    main()
