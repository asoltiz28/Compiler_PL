#!/usr/bin/env python

class AST:
    def arbol(self):
        raise NotImplementedError

    def __str__(self):
        return self.arbol()

class NodoAsignacion(AST):
    def __init__(self, izda, exp, linea):
        self.izda = izda
        self.exp = exp
        self.linea = linea

    def arbol(self):
        return '( "Asignacion"\n  "linea: %s" \n%s\n%s\n)' % (self.linea, self.izda, self.exp)

class NodoSi(AST):
    def __init__(self, exp, si, sino, linea):
        self.exp = exp
        self.si = si
        self.sino = sino
        self.linea = linea

    def arbol(self):
        return '( "Si" "linea: %s" %s\n %s\n %s\n )' % (self.linea, self.exp, self.si, self.sino)

class NodoMientras(AST):
    def __init__(self, exp, inst, linea):
        self.exp = exp
        self.inst = inst
        self.linea = linea

    def arbol(self):
        return '( "Mientras" "linea: %s" %s\n %s\n )' % (self.linea, self.exp, self.inst)

class NodoLee(AST):
    def __init__(self, var, linea):
        self.var = var
        self.linea = linea

    def arbol(self):
        return '( "Lee" "linea: %s" %s )' % (self.linea, self.var)

class NodoEscribe(AST):
    def __init__(self, exp, linea):
        self.exp = exp
        self.linea = linea

    def arbol(self):
        return '( "Escribe" "linea: %s" %s )' % (self.linea, self.exp)

class NodoCompuesta(AST):
    def __init__(self, lsen, linea):
        self.lsen = lsen
        self.linea = linea

    def arbol(self):
        r = ""
        for sent in self.lsen:
            r += sent.arbol() + "\n"
        return '( "Compuesta"\n %s)' % r

class NodoComparacion(AST):
    def __init__(self, izq, dcha, linea, op):
        self.izq = izq
        self.dcha = dcha
        self.linea = linea
        self.op = op
        self.tipo = None

    def arbol(self):
        return '( "Comparacion" "op: %s" "tipo: %s" "linea: %s" \n %s\n %s\n)' % (self.op, self.tipo, self.linea, self.izq, self.dcha)

class NodoAritmetico(AST):
    def __init__(self, izq, dcha, linea, op):
        self.izq = izq
        self.dcha = dcha
        self.linea = linea
        self.op = op
        self.tipo = None

    def arbol(self):
        return '( "Aritmetica" "op: %s" "tipo: %s" "linea: %s" \n %s\n %s\n)' % (self.op, self.tipo, self.linea, self.izq, self.dcha)

# Nodos añadidos

# Operación lógica binaria: Y (resto_term) u O (resto_exsimple).
class NodoLogico(AST):
    def __init__(self, izq, dcha, linea, op):
        self.izq = izq
        self.dcha = dcha
        self.linea = linea
        self.op = op
        self.tipo = None

    def arbol(self):
        return '( "Logica" "op: %s" "tipo: %s" "linea: %s" \n %s\n %s\n)' % (self.op, self.tipo, self.linea, self.izq, self.dcha)

# Negación lógica: factor -> NO factor. Tiene un solo hijo.
class NodoNo(AST):
    def __init__(self, exp, linea):
        self.exp = exp
        self.linea = linea
        self.tipo = None

    def arbol(self):
        return '( "No" "tipo: %s" "linea: %s" \n %s\n)' % (self.tipo, self.linea, self.exp)

# Construcción mal formada (error sintáctico o semántico). 
# Permite generar el AST aunque el programa tenga errores. 
# Su tipo es "ERROR" para que no provoque más errores de tipos en los nodos que lo contienen.
class NodoVacio(AST):
    def __init__(self, linea):
        self.linea = linea
        self.tipo = "ERROR"

    def arbol(self):
        return '( "Vacio" "linea: %s" )' % self.linea

class NodoEntero(AST):
    def __init__(self, valor, linea):
        self.valor = valor
        self.linea = linea
        self.tipo = "ENTERO"

    def arbol(self):
        return '( "Entero" "valor: %s" "tipo: %s" "linea: %s" )' % (self.valor, self.tipo, self.linea)

class NodoReal(AST):
    def __init__(self, valor, linea):
        self.valor = valor
        self.linea = linea
        self.tipo = "REAL"

    def arbol(self):
        return '( "Real" "valor: %s" "tipo: %s" "linea: %s" )' % (self.valor, self.tipo, self.linea)

class NodoBooleano(AST):
    def __init__(self, valor, linea):
        self.valor = valor
        self.linea = linea
        self.tipo = "BOOLEANO"

    def arbol(self):
        return '( "BOOLEANO" "valor: %s" "tipo: %s" "linea: %s" )' % (self.valor, self.tipo, self.linea)

class NodoAccesoVariable(AST):
    def __init__(self, var, linea, tipo):
        self.var = var
        self.linea = linea
        self.tipo = tipo

    def arbol(self):
        return '( "AccesoVariable" "v: %s" "tipo: %s" "linea: %s" )' % (self.var, self.tipo, self.linea)

class NodoAccesoVector(AST):
    def __init__(self, vect, exp, linea, tipo):
        self.vect = vect
        self.exp = exp
        self.linea = linea
        self.tipo = tipo

    def arbol(self):
        return '( "AccesoVector" "tipo: %s" "linea: %s" %s\n %s\n)' % (self.tipo, self.linea, self.vect, self.exp)