#!/usr/bin/env python
"""Analizador sintáctico descendente recursivo del lenguaje de la práctica."""

import sys
from pathlib import Path
import analex
import flujo
import simbolos
import AST_codigo as AST

class AnalizadorSintactico:
    """Reconoce programas usando el analizador léxico recibido."""

    # PRIMEROS(instruccion), según la gramática: un bloque no es instrucción
    # suelta; INICIO solo aparece en instrucciones y en el cuerpo del programa.
    INICIO_SENTENCIA = {
        "Identif", "PR:SI", "PR:MIENTRAS", "PR:LEE", "PR:ESCRIBE",
    }
    INICIO_EXPRESION = {"Identif", "Numero", "ParentAp",
                        "PR:NO", "PR:CIERTO", "PR:FALSO"}
    # PRIMEROS(tipo_std): conserva declaraciones válidas al recuperar un ':' ausente.
    INICIO_TIPO = {"PR:ENTERO", "PR:REAL", "PR:BOOLEANO"}
    # Puntos de sincronización de listas y cuerpos (FOLLOW de sus producciones).
    SINCRONIZACION = {"PtoComa", "PR:FIN", "PR:SINO", "EOF"}

    def __init__(self, lexico):
        self.lexico = lexico
        self.errores = 0
        self.token_actual = None
        # Evita informar dos veces el mismo token si varias comprobaciones
        # consecutivas tropiezan con el mismo error sintáctico.
        self._ultimo_token_con_error = None
        self.tabla = simbolos.TablaSimbolos()
        self.avanza()

    # Obtiene el siguiente componente léxico.
    def avanza(self):
        siguiente = getattr(self.lexico, "siguiente", None)
        if siguiente is None:
            siguiente = getattr(self.lexico, "Analiza", None)
        if siguiente is None:
            raise AttributeError("El analizador léxico no tiene siguiente()")
        self.token_actual = siguiente()
        return self.token_actual

    def _clave(self, token=None):
        token = token or self.token_actual
        if token is None:
            return "EOF"
        categoria = getattr(token, "cat", type(token).__name__)
        valor = getattr(token, "valor", None)
        if categoria == "PR" and valor is not None:
            return f"PR:{valor}"
        return categoria

    def _es(self, esperado):
        if isinstance(esperado, (set, frozenset, tuple, list)):
            return any(self._es(elemento) for elemento in esperado)
        return self._clave() == esperado

    def _nombre_token(self):
        if self.token_actual is None:
            return "fin de archivo"
        valor = getattr(self.token_actual, "valor", None)
        if valor is not None:
            return f"{self._clave()} ({valor})"
        return self._clave()

    # Descarta tokens hasta llegar a un punto seguro de la gramática.
    def sincroniza(self, conjunto_sincronizacion):
        while self._clave() not in conjunto_sincronizacion and not self._es("EOF"):
            self.avanza()

    def _error(self, esperado):
        if self.token_actual is self._ultimo_token_con_error:
            return
        self._ultimo_token_con_error = self.token_actual
        linea = getattr(getattr(self, "token_actual", None), "linea", 0)
        print(
            f"ERROR SINTACTICO (linea {linea}): se esperaba {esperado}; "
            f"se encontró {self._nombre_token()}"
        )
        self.errores += 1

    #metodos de apoyo 
    def _error_semantico(self,linea,mensaje):
        print(f"ERROR SEMANTICO (linea {linea}): {mensaje}")
        self.errores += 1

    def declarar_variable(self, linea, tipo, nombre, clase):
        if self.tabla.Exists(nombre):
            self._error_semantico(linea, f"'{nombre}' ya está declarado")
            return False
        self.tabla.InsertSymbol(nombre, {"tipo": tipo, "clase": clase, "linea": linea})
        return True

    # Comprueba un terminal y continúa aunque haya un error.
    def comprueba(self, categoria_esperada):
        if self._es(categoria_esperada):
            self.avanza()
            return True
        if isinstance(categoria_esperada, (set, frozenset, tuple, list)):
            esperado = "uno de " + ", ".join(sorted(categoria_esperada))
            sincronizacion = (set(categoria_esperada) | self.SINCRONIZACION |
                              self.INICIO_SENTENCIA | self.INICIO_TIPO)
        else:
            esperado = categoria_esperada
            sincronizacion = ({categoria_esperada} | self.SINCRONIZACION |
                              self.INICIO_SENTENCIA | self.INICIO_TIPO)
        self._error(esperado)
        # Modo pánico: avanzar hasta el terminal esperado o un inicio seguro
        # (FIRST de instrucción/tipo) o un límite (FOLLOW como ';', FIN o SINO).
        self.sincroniza(sincronizacion)
        # El terminal encontrado ya satisface esta producción: consumirlo aquí
        # evita que el siguiente análisis vuelva a fallar en el mismo sitio.
        if self._es(categoria_esperada):
            self.avanza()
            return True
        return False

    # Programa -> PROGRAMA id ; decl_var instrucciones .
    # (el cuerpo del programa va siempre entre INICIO y FIN, apartado 2.1 del PDF)
    def analiza_programa(self):
        correcto = True
        correcto = self.comprueba("PR:PROGRAMA") and correcto
        # se guarda en la tabla para que ninguna variable pueda llamarse igual que el programa
        token = self.token_actual
        if self.comprueba("Identif"):
            self.declarar_variable(getattr(token, "linea", 0), None, getattr(token, "valor", None), "programa")
        else:
            correcto = False
        correcto = self.comprueba("PtoComa") and correcto
        self.analiza_declaraciones()
        correcto = self.comprueba("PR:INICIO") and correcto
        self.analiza_lista_sentencias({"PR:FIN"})
        correcto = self.comprueba("PR:FIN") and correcto
        correcto = self.comprueba("Punto") and correcto
        if not self._es("EOF"):
            self._error("EOF")
            self.sincroniza({"EOF"})
            correcto = False
        return correcto and self.errores == 0

    # decl_var -> VAR lista_id : tipo_std ; decl_v | λ
    # decl_v   -> ( lista_id : tipo_std ; )*
    # Otra declaración empieza por PRIMEROS(lista_id) = {id}.
    def analiza_declaraciones(self):
        if self._es("PR:VAR"):
            self.avanza()
            self.analiza_declaracion()
            while self._es("Identif"):
                self.analiza_declaracion()
            if self._es("PR:VAR"):
                # decl_v repite declaraciones sin repetir VAR; INICIO delimita
                # inequívocamente las declaraciones del cuerpo (PDF, apartado 2.1).
                self._error("PR:INICIO")
                self.sincroniza({"PR:INICIO", "EOF"})

    # Una declaración: lista_id : tipo_std ;
    # lista_id -> id resto_listaid
    # resto_listaid -> , lista_id | λ
    def analiza_declaracion(self):
        if not self._es("Identif"):
            self._error("Identif")
            self.sincroniza({"PtoComa", "PR:INICIO", "EOF"})
            if self._es("PtoComa"):
                self.avanza()
            return False
        ids = [self.token_actual]
        self.avanza()
        while self._es("Coma"):
            self.avanza()
            token = self.token_actual
            if self.comprueba("Identif"):
                ids.append(token)
        self.comprueba("DosPtos")
        tipo = self.analiza_tipo()
        for id_token in ids:
            self.declarar_variable(getattr(id_token, "linea", 0), tipo, getattr(id_token, "valor", None), "variable")    
        return self.comprueba("PtoComa")
    
    # devuelve el tipo leido ("ENTERO", "REAL" o "BOOLEANO") o "ERROR" si no es ninguno de ellos.
    def analiza_tipo(self):
        if self._es({"PR:ENTERO", "PR:REAL", "PR:BOOLEANO"}):
            tipo = getattr(self.token_actual, "valor", "ERROR")
            self.avanza()
            return tipo
        self._error("PR:ENTERO, PR:REAL o PR:BOOLEANO")
        self.sincroniza({"PtoComa", "PR:INICIO", "EOF"})
        return "ERROR"
# lista_inst -> instrucción ; lista_inst | λ
    def analiza_lista_sentencias(self, siguientes):
        while self._clave() in self.INICIO_SENTENCIA:
            self.analiza_sentencia()
            if not self.comprueba("PtoComa"):
                self.sincroniza(set(siguientes) | self.INICIO_SENTENCIA |
                                {"PtoComa", "EOF"})
                if self._es("PtoComa"):
                    self.avanza()
    # instrucciones -> INICIO lista_inst FIN | instrucción
    def analiza_instrucciones(self):
        # Producción instrucciones -> bloque | instrucción. Las listas llaman
        # a analiza_sentencia directamente, por eso no aceptan bloques sueltos.
        if self._es("PR:INICIO"):
            return self.analiza_bloque()
        return self.analiza_sentencia()

    # instrucción -> inst_simple | inst_es
    #              | SI expresión ENTONCES instrucciones SINO instrucciones
    #              | MIENTRAS expresión HACER instrucciones
    # inst_simple -> id opasigna expresión
    def analiza_sentencia(self):
        if self._es("Identif"):
            token = self.token_actual
            self.avanza()
            nombre = token.valor
            linea = token.linea
            izda = AST.NodoAccesoVariable(nombre, linea, self.tipo_de(nombre, linea))
            # si falta algo, no analizar lo que ya no esta
            if self.comprueba("OpAsigna") or self._clave() in self.INICIO_EXPRESION: 
                exp = self.analiza_expresion()
                self.comprueba_asignacion(izda.tipo, getattr(exp, "tipo", "ERROR"), linea)
                return AST.NodoAsignacion(izda, exp, linea)
            return AST.NodoVacio(linea)
        elif self._es("PR:SI"):
            self.analiza_si()
        elif self._es("PR:MIENTRAS"):
            self.analiza_mientras()
        elif self._es("PR:LEE") or self._es("PR:ESCRIBE"):
            self.analiza_entrada_salida()
        else:
            self._error("inicio de sentencia")
            self.sincroniza(self.SINCRONIZACION | self.INICIO_SENTENCIA)

    # instrucciones -> INICIO lista_inst FIN
    def analiza_bloque(self):
        self.comprueba("PR:INICIO")
        self.analiza_lista_sentencias({"PR:FIN"})
        self.comprueba("PR:FIN")

    # instrucción -> SI expresión ENTONCES instrucciones SINO instrucciones
    def analiza_si(self):
        self.avanza()
        #self.comprueba("ParentAp")
        self.analiza_expresion()
        #self.comprueba("ParentCi")
        self.comprueba("PR:ENTONCES")
        self.analiza_instrucciones()
        # Si falta SINO, no analizar un cuerpo inexistente: permite recuperar
        # en el separador y reportar después errores reales de la siguiente línea.
        if self.comprueba("PR:SINO"):
            self.analiza_instrucciones()

        #if self._es("PR:SINO"):
            #self.avanza()
            #self.analiza_sentencia()

    # instrucción -> MIENTRAS expresión HACER instrucciones
    def analiza_mientras(self):
        self.avanza()
        #self.comprueba("ParentAp")
        self.analiza_expresion()
        #self.comprueba("ParentCi")
        self.comprueba("PR:HACER")
        self.analiza_instrucciones()

    # inst_es -> LEE ( id ) | ESCRIBE ( expr_simple )
    def analiza_entrada_salida(self):
        if self._es("PR:LEE"):
            self.avanza()
            self.comprueba("ParentAp")
            if self._es("Identif"):
                self.avanza()
            else:
                self._error("Identif")
            self.comprueba("ParentCi")
        elif self._es("PR:ESCRIBE"):
            self.avanza()
            self.comprueba("ParentAp")
            self.analiza_expresion_simple()
            self.comprueba("ParentCi")

    # expresión  -> expr_simple resto_expr
    # resto_expr -> oprel expr_simple | λ
    def analiza_expresion(self):
        izquierda = self.analiza_expresion_simple()
        if not self._es("OpRel"):
            return izquierda

        operador = self.token_actual
        self.avanza()
        derecha = self.analiza_expresion_simple()
        linea = getattr(operador, "linea", 0)
        op = getattr(operador, "valor", "")
        tipo_izq = getattr(izquierda, "tipo", "ERROR")
        tipo_der = getattr(derecha, "tipo", "ERROR")
        nodo = AST.NodoComparacion(izquierda, derecha, linea, op)

        if "ERROR" in (tipo_izq, tipo_der):
            setattr(nodo, "tipo", "ERROR")
            return nodo

        numericos = {"ENTERO", "REAL"}
        comparaciones_orden = {"SimMenor", "SimMayor", "SimMenIgual", "SimMayIgual"}
        if op in comparaciones_orden:
            valido = tipo_izq in numericos and tipo_der in numericos
        else:
            valido = ((tipo_izq in numericos and tipo_der in numericos)
                      or tipo_izq == tipo_der == "BOOLEANO")

        if valido:
            setattr(nodo, "tipo", "BOOLEANO")
        else:
            self._error_semantico(linea, f"operandos incompatibles para {op}")
            setattr(nodo, "tipo", "ERROR")
        return nodo

    def analiza_expresion_simple(self):
        izquierda = self.analiza_termino()
        while self._es("OpAdd") or self._es("PR:O"):
            operador = self.token_actual
            self.avanza()
            derecha = self.analiza_termino()
            linea = getattr(operador, "linea", 0)

            if getattr(operador, "cat", "") == "OpAdd":
                tipo_izq = getattr(izquierda, "tipo", "ERROR")
                tipo_der = getattr(derecha, "tipo", "ERROR")
                nodo = AST.NodoAritmetico(
                    izquierda, derecha, linea, getattr(operador, "valor", "")
                )
                valido = tipo_izq in {"ENTERO", "REAL"} and tipo_der in {"ENTERO", "REAL"}
                tipo_resultado = "REAL" if "REAL" in (tipo_izq, tipo_der) else "ENTERO"
                nombre_op = getattr(operador, "valor", "")
            else:
                tipo_izq = getattr(izquierda, "tipo", "ERROR")
                tipo_der = getattr(derecha, "tipo", "ERROR")
                nodo = AST.NodoLogico(izquierda, derecha, linea, "O")
                valido = tipo_izq == tipo_der == "BOOLEANO"
                tipo_resultado = "BOOLEANO"
                nombre_op = "O"

            if "ERROR" in (tipo_izq, tipo_der):
                setattr(nodo, "tipo", "ERROR")
            elif not valido:
                self._error_semantico(linea, f"operandos incompatibles para {nombre_op}")
                setattr(nodo, "tipo", "ERROR")
            else:
                setattr(nodo, "tipo", tipo_resultado)
            izquierda = nodo
        return izquierda

    def analiza_termino(self):
        izquierda = self.analiza_factor()
        while self._es("OpMult") or self._es("PR:Y"):
            operador = self.token_actual
            self.avanza()
            derecha = self.analiza_factor()
            linea = getattr(operador, "linea", 0)

            if getattr(operador, "cat", "") == "OpMult":
                tipo_izq = getattr(izquierda, "tipo", "ERROR")
                tipo_der = getattr(derecha, "tipo", "ERROR")
                op = getattr(operador, "valor", "")
                nodo = AST.NodoAritmetico(izquierda, derecha, linea, op)
                valido = tipo_izq in {"ENTERO", "REAL"} and tipo_der in {"ENTERO", "REAL"}
                tipo_resultado = (
                    "REAL" if op == "SimDiv" or "REAL" in (tipo_izq, tipo_der)
                    else "ENTERO"
                )
                nombre_op = op
            else:
                tipo_izq = getattr(izquierda, "tipo", "ERROR")
                tipo_der = getattr(derecha, "tipo", "ERROR")
                nodo = AST.NodoLogico(izquierda, derecha, linea, "Y")
                valido = tipo_izq == tipo_der == "BOOLEANO"
                tipo_resultado = "BOOLEANO"
                nombre_op = "Y"

            if "ERROR" in (tipo_izq, tipo_der):
                setattr(nodo, "tipo", "ERROR")
            elif not valido:
                self._error_semantico(linea, f"operandos incompatibles para {nombre_op}")
                setattr(nodo, "tipo", "ERROR")
            else:
                setattr(nodo, "tipo", tipo_resultado)
            izquierda = nodo
        return izquierda

    def analiza_factor(self):
        if self._es("Identif"):
            token = self.token_actual
            self.avanza()
            nombre = getattr(token, "valor", None)
            linea = getattr(token, "linea", 0)
            return AST.NodoAccesoVariable(nombre, linea, self.tipo_de(nombre, linea))

        if self._es("Numero"):
            token = self.token_actual
            self.avanza()
            clase = AST.NodoReal if isinstance(getattr(token, "valor", None), float) else AST.NodoEntero
            return clase(getattr(token, "valor", None), getattr(token, "linea", 0))

        if self._es({"PR:CIERTO", "PR:FALSO"}):
            token = self.token_actual
            self.avanza()
            return AST.NodoBooleano(getattr(token, "valor", None), getattr(token, "linea", 0))

        if self._es("PR:NO"):
            operador = self.token_actual
            self.avanza()
            exp = self.analiza_factor()
            linea = getattr(operador, "linea", 0)
            nodo = AST.NodoNo(exp, linea)
            tipo_exp = getattr(exp, "tipo", "ERROR")
            if tipo_exp == "ERROR":
                setattr(nodo, "tipo", "ERROR")
            elif tipo_exp != "BOOLEANO":
                self._error_semantico(linea, "NO requiere un operando BOOLEANO")
                setattr(nodo, "tipo", "ERROR")
            else:
                setattr(nodo, "tipo", "BOOLEANO")
            return nodo

        if self._es("ParentAp"):
            linea = getattr(self.token_actual, "linea", 0)
            ultimo_error_sintactico = getattr(self, "_ultimo_token_con_error", None)
            self.avanza()
            exp = self.analiza_expresion()
            cierre_correcto = self.comprueba("ParentCi")
            sintaxis_incorrecta = (
                not cierre_correcto
                or getattr(self, "_ultimo_token_con_error", None) is not ultimo_error_sintactico
            )
            if sintaxis_incorrecta:
                nodo = AST.NodoVacio(linea)
                setattr(nodo, "tipo", "ERROR")
                return nodo
            return exp

        linea = getattr(getattr(self, "token_actual", None), "linea", 0)
        self._error("factor")
        self.sincroniza({"OpAdd", "OpMult", "OpRel", "PR:Y", "PR:O",
                         "ParentCi", "PtoComa", "EOF"})
        nodo = AST.NodoVacio(linea)
        setattr(nodo, "tipo", "ERROR")
        return nodo

    # Tipo de una variable según la tabla de símbolos, o "ERROR" si no está
    # declarada o no es una variable (por ejemplo, el nombre del programa).
    def tipo_de(self, nombre, linea):
        if not self.tabla.Exists(nombre):
            self._error_semantico(linea, f"'{nombre}' no está declarada")
            # Se guarda con tipo ERROR para no repetir el error si vuelve a aparecer.
            self.tabla.InsertSymbol(nombre, {"tipo": "ERROR", "clase": "variable", "linea": linea})
            return "ERROR"
        if self.tabla.GetValue(nombre, "clase") != "variable":
            self._error_semantico(linea, f"'{nombre}' no es una variable")
            return "ERROR"
        return self.tabla.GetValue(nombre, "tipo")

    # Restricciones 3 y 4: se puede asignar el mismo tipo, o un ENTERO a un REAL.
    # Si alguno ya es ERROR no se avisa otra vez (el error ya se dio antes).
    def comprueba_asignacion(self, tipo_var, tipo_exp, linea):
        if "ERROR" in (tipo_var, tipo_exp):
            return
        if tipo_var == tipo_exp:
            return
        if tipo_var == "REAL" and tipo_exp == "ENTERO":
            return
        self._error_semantico(linea, f"no se puede asignar {tipo_exp} a una variable {tipo_var}")
    # Nombre del esqueleto anterior, conservado para no romper llamadas.
    def Programa(self):
        return self.analiza_programa()

Sintactico = AnalizadorSintactico

def _ruta_fichero(argumento):
    ruta = Path(argumento)
    if ruta.is_absolute():
        return ruta
    return Path(__file__).resolve().parent / ruta

if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Uso: python anasint.py fichero")
    fichero = _ruta_fichero(sys.argv[1])
    analizador_lexico = analex.AnalizadorLexico(flujo.Flujo(str(fichero)))
    sintactico = AnalizadorSintactico(analizador_lexico)
    if sintactico.analiza_programa():
        print(f"Analisis sintactico SATISFACTORIO. Fichero: {fichero} CORRECTO")
    else:
        print(f"Analisis sintactico CON ERRORES. Fichero: {fichero} ERRONEO")
