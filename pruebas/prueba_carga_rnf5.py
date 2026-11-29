"""Prueba de carga de RNF5: la planilla de 100 empleados debe generarse en menos de 20 segundos.

Se ejecuta DENTRO del contenedor de la API, porque la API no publica su puerto:

    docker compose exec -T api-service python - < pruebas/prueba_carga_rnf5.py

Qué hace:
  1. Crea 100 empleados de prueba (cédulas que empiezan con "PC").
  2. Genera 3 planillas de períodos de prueba (año 2099) y mide cuánto tarda cada una.
  3. Revisa que los totales cuadren con el detalle.
  4. Desactiva los 100 empleados de prueba, para que no aparezcan como activos.

Las planillas de prueba quedan guardadas con períodos 2099-MM, fáciles de reconocer.
"""
import json
import time
import urllib.error
import urllib.request
from decimal import Decimal

from app.security import create_token  # el script corre en /srv dentro del contenedor

API = "http://localhost:8000"
N_EMPLEADOS = 100
N_PLANILLAS = 3
LIMITE_SEGUNDOS = 20.0

TOKEN, _ = create_token(0, "prueba-carga", "administrador")


def llamar(metodo, ruta, cuerpo=None):
    datos = json.dumps(cuerpo).encode() if cuerpo is not None else None
    req = urllib.request.Request(API + ruta, data=datos, method=metodo)
    req.add_header("Authorization", "Bearer " + TOKEN)
    req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            return resp.status, json.loads(resp.read() or b"null")
    except urllib.error.HTTPError as err:
        return err.code, json.loads(err.read() or b"null")


def main():
    corrida = time.strftime("%H%M%S")
    print(f"== Prueba de carga RNF5 ({N_EMPLEADOS} empleados, límite {LIMITE_SEGUNDOS:.0f} s) ==")

    # 1. Crear los empleados de prueba
    creados = []
    t0 = time.perf_counter()
    for i in range(1, N_EMPLEADOS + 1):
        estado, emp = llamar("POST", "/employees", {
            "cedula": f"PC{corrida}-{i:03d}",
            "first_name": "Prueba",
            "last_name": f"Carga {i:03d}",
            "position": "Analista",
            "department": "Pruebas",
            "base_salary": f"{800 + i * 7.35:.2f}",
            "hire_date": "2025-01-15",
        })
        if estado != 201:
            raise SystemExit(f"Error al crear el empleado {i}: {estado} {emp}")
        creados.append(emp["id"])
    print(f"Empleados de prueba creados: {len(creados)} en {time.perf_counter() - t0:.2f} s")

    try:
        # 2. Elegir períodos libres del año 2099
        _, planillas = llamar("GET", "/payroll")
        usados = {p["period"] for p in planillas}
        periodos = [f"2099-{m:02d}" for m in range(1, 13) if f"2099-{m:02d}" not in usados][:N_PLANILLAS]
        if len(periodos) < N_PLANILLAS:
            raise SystemExit("No quedan períodos libres en 2099 para la prueba.")

        # 3. Generar y medir
        tiempos = []
        for periodo in periodos:
            t0 = time.perf_counter()
            estado, pl = llamar("POST", "/payroll", {"period": periodo})
            dt = time.perf_counter() - t0
            if estado != 201:
                raise SystemExit(f"Error al generar la planilla {periodo}: {estado} {pl}")
            tiempos.append(dt)

            neto = sum(Decimal(d["net"]) for d in pl["details"])
            bruto = sum(Decimal(d["gross"]) for d in pl["details"])
            cuadra = neto == Decimal(pl["total_net"]) and bruto == Decimal(pl["total_gross"])
            print(f"Planilla {periodo}: {pl['employees_count']} empleados, "
                  f"{dt:.3f} s, totales {'cuadran' if cuadra else 'NO CUADRAN'}")
            if pl["employees_count"] < N_EMPLEADOS or not cuadra:
                raise SystemExit("La planilla no incluye a todos los empleados o sus totales no cuadran.")

        peor = max(tiempos)
        print(f"Tiempo máximo: {peor:.3f} s | promedio: {sum(tiempos) / len(tiempos):.3f} s")
        print("RESULTADO RNF5:", "CUMPLE" if peor < LIMITE_SEGUNDOS else "NO CUMPLE")
    finally:
        # 4. Desactivar los empleados de prueba
        for emp_id in creados:
            llamar("PUT", f"/employees/{emp_id}", {"is_active": False})
        print(f"Empleados de prueba desactivados: {len(creados)}")


main()