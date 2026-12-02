Practica 1 - Preparando nuestro procesador

1. Lectura de ficheros
2. Tabla de simbolos 
3. Arboles de busqueda
4. Representacion de expresiones sencillas 

## Analizador sintactico

Analizador descendente recursivo (`anasint.py`): un método por cada no
terminal de la gramática del Cuadro 1 del PDF, ya transformada a LL(1).

Uso:

```text
python3 anasint.py fichero.eje
```

Muestra cada error con su línea (`ERROR SINTACTICO (linea N): se esperaba X; se
encontró Y`) y termina con `SATISFACTORIO ... CORRECTO` o `CON ERRORES ...
ERRONEO`.

### 1. Transformaciones a LL(1)

| Regla original (Cuadro 1) | Problema | Regla transformada |
| --- | --- | --- |
| `expr_simple -> expr_simple opsuma término \| expr_simple O término \| término` | Recursividad por la izquierda: el método se llamaría a sí mismo sin consumir nada | `expr_simple -> término resto_exsimple` · `resto_exsimple -> opsuma término resto_exsimple \| O término resto_exsimple \| λ` |
| `expresión -> expr_simple oprel expr_simple \| expr_simple` | Prefijo común: las dos opciones empiezan por `expr_simple` | `expresión -> expr_simple resto_expr` · `resto_expr -> oprel expr_simple \| λ` |
| `instrucciones -> INICIO (instrucción ;)* FIN` | La repetición `*` no es una regla | `instrucciones -> INICIO lista_inst FIN` · `lista_inst -> instrucción ; lista_inst \| λ` |

### 2. Gramática transformada

```text
Programa       -> PROGRAMA id ; decl_var instrucciones .
decl_var       -> VAR lista_id : tipo_std ; decl_v | λ
decl_v         -> lista_id : tipo_std ; decl_v | λ
lista_id       -> id resto_listaid
resto_listaid  -> , lista_id | λ
tipo_std       -> ENTERO | REAL | BOOLEANO
instrucciones  -> INICIO lista_inst FIN | instrucción
lista_inst     -> instrucción ; lista_inst | λ
instrucción    -> inst_simple | inst_es
                | SI expresión ENTONCES instrucciones SINO instrucciones
                | MIENTRAS expresión HACER instrucciones
inst_simple    -> id opasigna expresión
inst_es        -> LEE ( id ) | ESCRIBE ( expr_simple )
expresión      -> expr_simple resto_expr
resto_expr     -> oprel expr_simple | λ
expr_simple    -> término resto_exsimple
resto_exsimple -> opsuma término resto_exsimple | O término resto_exsimple | λ
término        -> factor resto_term
resto_term     -> opmult factor resto_term | Y factor resto_term | λ
factor         -> id | num | ( expresión ) | NO factor | CIERTO | FALSO
```

En el código, las reglas recursivas por la derecha (`decl_v`, `resto_listaid`,
`lista_inst`, `resto_exsimple`, `resto_term`) se implementan con bucles
`while`, y las opciones con `λ` con un `if` sobre el token actual. Escrita así,
la gramática equivale a:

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

### 3. Tabla de PRIMEROS

| No terminal | PRIMEROS | Cómo se obtiene |
| --- | --- | --- |
| factor | id, num, `(`, NO, CIERTO, FALSO | Directo de sus opciones |
| resto_term | opmult, Y, λ | Directo |
| término | id, num, `(`, NO, CIERTO, FALSO | = PRIM(factor) |
| resto_exsimple | opsuma, O, λ | Directo |
| expr_simple | id, num, `(`, NO, CIERTO, FALSO | = PRIM(término) |
| resto_expr | oprel, λ | Directo |
| expresión | id, num, `(`, NO, CIERTO, FALSO | = PRIM(expr_simple) |
| inst_simple | id | Directo |
| inst_es | LEE, ESCRIBE | Directo |
| instrucción | id, LEE, ESCRIBE, SI, MIENTRAS | Unión de sus 4 opciones |
| lista_inst | id, LEE, ESCRIBE, SI, MIENTRAS, λ | PRIM(instrucción) ∪ {λ} |
| instrucciones | INICIO, id, LEE, ESCRIBE, SI, MIENTRAS | {INICIO} ∪ PRIM(instrucción) |
| tipo_std | ENTERO, REAL, BOOLEANO | Directo |
| resto_listaid | `,`, λ | Directo |
| lista_id | id | Directo |
| decl_v | id, λ | PRIM(lista_id) ∪ {λ} |
| decl_var | VAR, λ | Directo |
| Programa | PROGRAMA | Directo |

En el código: `INICIO_SENTENCIA` = PRIMEROS(instrucción), `INICIO_EXPRESION` =
PRIMEROS(expresión) e `INICIO_TIPO` = PRIMEROS(tipo_std).

### 4. Tabla de SIGUIENTES

| No terminal | SIGUIENTES | Cómo se obtiene |
| --- | --- | --- |
| Programa | $ | Es el axioma |
| decl_var | INICIO, id, LEE, ESCRIBE, SI, MIENTRAS | Le sigue instrucciones → PRIM(instrucciones) |
| decl_v | INICIO, id, LEE, ESCRIBE, SI, MIENTRAS | Al final de decl_var → SIG(decl_var) |
| lista_id | `:` | En decl_var y decl_v le sigue `:` |
| resto_listaid | `:` | Al final de lista_id → SIG(lista_id) |
| tipo_std | `;` | Siempre le sigue `;` |
| instrucciones | `.`, SINO, `;` | `.` (Programa), SINO (en el SI) y SIG(instrucción), porque está al final del SI y del MIENTRAS |
| instrucción | `;`, `.`, SINO | `;` (lista_inst) y SIG(instrucciones) |
| lista_inst | FIN | Le sigue FIN |
| inst_simple | `;`, `.`, SINO | = SIG(instrucción) |
| inst_es | `;`, `.`, SINO | = SIG(instrucción) |
| expresión | ENTONCES, HACER, `)`, `;`, `.`, SINO | ENTONCES/HACER (SI/MIENTRAS), `)` (factor) y SIG(inst_simple) |
| resto_expr | ENTONCES, HACER, `)`, `;`, `.`, SINO | = SIG(expresión) |
| expr_simple | oprel, ENTONCES, HACER, `)`, `;`, `.`, SINO | PRIM(resto_expr) sin λ, `)` (ESCRIBE) y SIG(expresión) |
| resto_exsimple | oprel, ENTONCES, HACER, `)`, `;`, `.`, SINO | = SIG(expr_simple) |
| término | opsuma, O, oprel, ENTONCES, HACER, `)`, `;`, `.`, SINO | PRIM(resto_exsimple) sin λ y SIG(expr_simple) |
| resto_term | opsuma, O, oprel, ENTONCES, HACER, `)`, `;`, `.`, SINO | = SIG(término) |
| factor | opmult, Y, opsuma, O, oprel, ENTONCES, HACER, `)`, `;`, `.`, SINO | PRIM(resto_term) sin λ y SIG(término) |

SIG(instrucción) y SIG(instrucciones) dependen la una de la otra; se calculan
repitiendo el proceso hasta que ninguno de los dos cambia.

### 5. Comprobación LL(1) y conflicto en decl_v

| Regla | Opción no λ empieza por | Si es λ, detrás viene | ¿LL(1)? |
| --- | --- | --- | --- |
| decl_var | VAR | INICIO, id, LEE, ESCRIBE, SI, MIENTRAS | Sí |
| decl_v | id | INICIO, **id**, LEE, ESCRIBE, SI, MIENTRAS | **No** |
| resto_listaid | `,` | `:` | Sí |
| lista_inst | id, LEE, ESCRIBE, SI, MIENTRAS | FIN | Sí |
| resto_expr | oprel | SIG(expresión) | Sí |
| resto_exsimple | opsuma, O | SIG(expr_simple) | Sí |
| resto_term | opmult, Y | SIG(término) | Sí |
| factor, instrucción, instrucciones, tipo_std, inst_es | Cada opción empieza por un token distinto | Sin λ | Sí |

Según el Cuadro 1, el cuerpo del programa puede ser una sola instrucción sin
`INICIO`. Entonces, en `PROGRAMA p; VAR x:ENTERO; y ...`, el `id` puede empezar
otra declaración (`y : REAL;`) o la instrucción del programa (`y := 1`), y con un
solo token no se puede decidir.

Solución adoptada: el apartado 2.1 del PDF dice que el cuerpo del programa
va siempre entre `INICIO` y `FIN`. Con eso SIGUIENTES(decl_v) = {INICIO}, el
conflicto desaparece y basta con repetir declaraciones mientras el token sea un
`Identif`. Por ello se permite un solo `VAR`, seguido de una o más
declaraciones; un segundo `VAR` es un error. Detrás de `HACER`, `ENTONCES` y
`SINO` sí se admiten las dos formas de `instrucciones`, y ahí no hay conflicto
porque PRIM(instrucción) no contiene `INICIO`.

El ejemplo del apartado 5 declara `INTEGER`, que no está en `tipo_std`; el
analizador lo marca como error. `Prueba1.eje` usa `ENTERO`.

### 6. Detalles de implementación

| Método | No terminal | Cómo decide |
| --- | --- | --- |
| `analiza_programa` | Programa | Secuencia fija; el cuerpo siempre `INICIO lista_inst FIN` |
| `analiza_declaraciones` | decl_var, decl_v | `if VAR`, luego `while Identif` |
| `analiza_declaracion` | lista_id : tipo_std ; | `while Coma` para resto_listaid |
| `analiza_tipo` | tipo_std | Token en PRIMEROS(tipo_std) |
| `analiza_lista_sentencias` | lista_inst | `while` token en PRIMEROS(instrucción) |
| `analiza_instrucciones` | instrucciones | `INICIO` → bloque; si no, una instrucción |
| `analiza_sentencia` | instrucción | Elige por id, SI, MIENTRAS, LEE/ESCRIBE |
| `analiza_bloque` | INICIO lista_inst FIN | Secuencia fija |
| `analiza_si` / `analiza_mientras` | instrucción (SI / MIENTRAS) | Secuencia fija |
| `analiza_entrada_salida` | inst_es | LEE → `( id )`; ESCRIBE → `( expr_simple )` |
| `analiza_expresion` | expresión, resto_expr | `if OpRel` |
| `analiza_expresion_simple` | expr_simple, resto_exsimple | `while OpAdd o O` |
| `analiza_termino` | término, resto_term | `while OpMult o Y` |
| `analiza_factor` | factor | Una opción por token de PRIMEROS(factor) |

La gramatica distingue `instrucciones` de `instruccion`: un bloque `INICIO ...
FIN` se acepta como cuerpo de `SI` o `MIENTRAS` y como cuerpo del programa,
pero no como elemento suelto de `lista_inst`.

#### Recuperacion de errores (modo pánico)

`comprueba` informa del token inesperado y descarta entrada hasta encontrar el
terminal esperado o un punto seguro: `PtoComa`, `FIN`, `SINO`, `EOF`, el inicio
de otra instruccion o el inicio de un tipo. Si la sincronizacion llega al
terminal esperado, lo consume y continua. Los errores sobre el mismo token se
emiten una sola vez. Si falta `SINO`, el analizador no intenta leer su cuerpo;
asi evita errores derivados al llegar a `EOF` y puede continuar con la
siguiente instruccion.

Así, el analizador no se detiene en el primer error: en un programa con un SI
sin SINO en la línea 4 y `y := ;` en la línea 5 informa de los dos errores,
cada uno con su línea.

#### Errores léxicos

`>>` no es un operador del lenguaje, pero sus caracteres sí están permitidos:
el léxico devuelve dos tokens `>` y es el sintáctico el que detecta el error.
Los errores léxicos solo se producen por caracteres no permitidos (por ejemplo
`@`).

### 7. Pruebas

La carpeta `pruebas/` contiene programas correctos (`ok_*.eje`, deben dar
CORRECTO) y programas con errores (`err_*.eje`, deben dar ERRONEO con el error
en la línea indicada). Para ejecutarlas todas:

```text
for f in pruebas/*.eje; do echo "== $f"; python3 anasint.py "$f"; done
```

| Qué se prueba | Ficheros |
| --- | --- |
| SI / MIENTRAS, con y sin paréntesis, con bloques y anidados | `ok_si`, `ok_si-par`, `ok_si_bloques`, `mientras`, `ok_mientras_simple`, `ok_anidado` |
| Declaraciones | `ok_decl_varias`, `ok_sin_var`, `err_dos_var`, `err_decl_sin_dosptos`, `err_integer` |
| Expresiones y operadores | `ok_expr`, `ok_ops`, `ok_real`, `ok_resta`, `err_signo`, `err_oprel_doble`, `err_igual_asigna`, `err_mayor_doble` |
| LEE / ESCRIBE | `ok_es`, `err_lee_vacio`, `err_lee_expr`, `err_escribe_vacio`, `err_escribe_oprel` |
| Estructura del programa | `ok_cuerpo_vacio`, `ok_coment`, `err_sin_fin`, `err_sin_punto`, `err_bloque_suelto`, `err_si_sin_sino` |
| `;` | `err_falta_ptocoma`, `err_ultima_sin_ptocoma`, `err_doble_ptocoma` |
| Varios errores en un programa (modo pánico) | `caso_error`, `err_dos_errores_sino` |
| Error léxico | `err_lex` |
