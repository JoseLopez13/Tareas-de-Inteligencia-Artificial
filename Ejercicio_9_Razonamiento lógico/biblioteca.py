# Base de conocimiento 
hechos = [
    ("Estudiante", "Ana"),
    ("Estudiante", "Luis"),
    ("Profesor", "Marta"),
    ("TieneCredencial", "Ana"),
    ("TieneCredencial", "Marta"),
    ("HorarioNocturno", "Hoy")
]

# Reglas respetando el orden de la tabla 
reglas = [
    {"id": "R_miembro_est", "if": [("Estudiante", "x"), ("TieneCredencial", "x")], "then": ("Miembro", "x")},
    {"id": "R_miembro_prof", "if": [("Profesor", "x")], "then": ("Miembro", "x")},
    {"id": "R_acceso", "if": [("Miembro", "x"), ("HorarioNocturno", "Hoy")], "then": ("AccesoNoche", "x")},
    {"id": "R_beca", "if": [("Estudiante", "x"), ("TieneCredencial", "x")], "then": ("Becario", "x")}
]

# Funciones de Unificacion 
def es_variable(termino):
    return termino[0].islower()

def unifica_atomos(atomo1, atomo2, theta):
    if atomo1[0] != atomo2[0]: return None
    nuevo_theta = theta.copy()
    for arg1, arg2 in zip(atomo1[1:], atomo2[1:]):
        #esto para verificar si la variable tiene un valor previo 
        val1 = nuevo_theta.get(arg1, arg1) if es_variable(arg1) else arg1
        val2 = nuevo_theta.get(arg2, arg2) if es_variable(arg2) else arg2
        
        if val1 == val2: continue
        elif es_variable(val1): nuevo_theta[val1] = val2
        elif es_variable(val2): nuevo_theta[val2] = val1
        else: return None
    return nuevo_theta

def sustituir(atomo, theta):
    return (atomo[0],) + tuple(theta.get(arg, arg) if es_variable(arg) else arg for arg in atomo[1:])

# Encadenamiento hacia adelante (Forward Chaining)
def forward_chaining(hechos_iniciales, reglas):
    conocidos = set(hechos_iniciales)
    orden_inferidos = []
    
    while True:
        nuevos = []
        for regla in reglas:
            # Encontrar todas las combinaciones para las premisas
            def evaluar_premisas(premisas, theta, lista_hechos):
                if not premisas: yield theta; return
                for h in lista_hechos:
                    nuevo_th = unifica_atomos(premisas[0], h, theta)
                    if nuevo_th is not None:
                        yield from evaluar_premisas(premisas[1:], nuevo_th, lista_hechos)
            
            for theta in evaluar_premisas(regla["if"], {}, list(conocidos)):
                conclusion = sustituir(regla["then"], theta)
                if conclusion not in conocidos and conclusion not in nuevos:
                    nuevos.append(conclusion)
        
        if not nuevos: break
        for n in nuevos:
            conocidos.add(n)
            orden_inferidos.append(n)
            
    return orden_inferidos

# Encadenamiento hacia atras (Backward Chaining)
def backward_chaining(meta, hechos, reglas):
    traza = []
    
    def probar_meta(objetivo, visitados):
        # Primero revisamos si ya es un hecho
        if objetivo in hechos:
            traza.append(f"Éxito: {objetivo} es un hecho.")
            return True
            
        # Si no, buscamos en las reglas
        for regla in reglas:
            theta = unifica_atomos(regla["then"], objetivo, {})
            if theta is not None:
                traza.append(f"Prueba REGLA {regla['id']} para meta: {objetivo}")
                if objetivo in visitados:
                    traza.append(f"  Ciclo detectado en {objetivo}, cortando.")
                    continue
                
                exito_regla = True
                for premisa in regla["if"]:
                    premisa_sustituida = sustituir(premisa, theta)
                    if not probar_meta(premisa_sustituida, visitados + [objetivo]):
                        exito_regla = False
                        break
                
                if exito_regla:
                    traza.append(f"Éxito con REGLA {regla['id']} para meta {objetivo}")
                    return True
        return False

    resultado = probar_meta(meta, [])
    return resultado, traza

# Ejecutamos las consultas
print("--- ENCADENAMIENTO HACIA ADELANTE ---")
inferidos = forward_chaining(hechos, reglas)
for i, atomo in enumerate(inferidos, 1):
    print(f"{i}. {atomo[0]}({atomo[1]})")

print("\n--- ENCADENAMIENTO HACIA ATRÁS ---")
consultas = [("AccesoNoche", "Ana"), ("AccesoNoche", "Luis"), ("AccesoNoche", "Marta")]

for c in consultas:
    print(f"\nConsulta: {c[0]}({c[1]})")
    probada, traza = backward_chaining(c, hechos, reglas)
    print(f"Probada: {'SÍ' if probada else 'NO'}")
    for paso in traza:
        print("  ->", paso)