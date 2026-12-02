Practica 1 - Preparando nuestro procesador

1. Lectura de ficheros
2. Tabla de simbolos 
3. Arboles de busqueda
4. Representacion de expresiones sencillas 

## Analizador sintactico

### Gramatica LL(1)

Las repeticiones se implementan con bucles y las alternativas opcionales con
decisiones por anticipacion. Asi se evita la recursividad por la izquierda:

```text
decl_var       -> VAR declaracion decl_v | lambda
decl_v         -> declaracion decl_v | lambda
declaracion    -> lista_id : tipo ;
lista_id       -> id ( , id )*
lista_inst     -> ( instruccion ; )*
instrucciones  -> INICIO lista_inst FIN | instruccion
instruccion    -> asignacion | entrada_salida
                | SI expresion ENTONCES instrucciones SINO instrucciones
                | MIENTRAS expresion HACER instrucciones
expresion      -> expresion_simple ( oprel expresion_simple )?
expresion_simple -> termino ( (opadd | O) termino )*
termino        -> factor ( (opmult | Y) factor )*
factor         -> id | numero | CIERTO | FALSO | NO factor
                | ( expresion )
```

Los conjuntos de anticipacion que dirigen las decisiones principales son:

| No terminal | PRIMEROS | SIGUIENTES relevantes |
| --- | --- | --- |
| `decl_var` | `VAR`, lambda | `INICIO` |
| `decl_v` | `Identif`, lambda | `INICIO` |
| `declaracion` | `Identif` | `Identif`, `INICIO` |
| `lista_inst` | `Identif`, `LEE`, `ESCRIBE`, `SI`, `MIENTRAS`, lambda | `FIN` |
| `instrucciones` | `INICIO`, `Identif`, `LEE`, `ESCRIBE`, `SI`, `MIENTRAS` | `SINO`, `PtoComa`, `FIN` |
| `factor` | `Identif`, `Numero`, `ParentAp`, `NO`, `CIERTO`, `FALSO` | operadores y cierres de expresion |

La tabla completa de PRIMEROS y SIGUIENTES se conserva en el documento de la
practica. El cuerpo del programa siempre empieza por `INICIO` y termina en
`FIN` (apartado 2.1 del PDF). Esto resuelve el conflicto de `decl_v`: una nueva
declaracion empieza por `Identif`, mientras que el fin de las declaraciones
se reconoce por `INICIO`. Por ello se permite un solo `VAR`, seguido de una o
mas declaraciones.

### Recuperacion de errores

`comprueba` informa del token inesperado y descarta entrada hasta encontrar el
terminal esperado o un punto seguro: `PtoComa`, `FIN`, `SINO`, `EOF`, el inicio
de otra instruccion o el inicio de un tipo. Si la sincronizacion llega al
terminal esperado, lo consume y continua. Los errores sobre el mismo token se
emiten una sola vez. Si falta `SINO`, el analizador no intenta leer su cuerpo;
asi evita errores derivados al llegar a `EOF` y puede continuar con la
siguiente instruccion.

La gramatica distingue `instrucciones` de `instruccion`: un bloque `INICIO ...
FIN` se acepta como cuerpo de `SI` o `MIENTRAS` y como cuerpo del programa,
pero no como elemento suelto de `lista_inst`.
