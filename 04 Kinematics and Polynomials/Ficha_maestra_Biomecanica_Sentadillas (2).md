# Ficha maestra del proyecto de biomecánica de sentadillas

**Proyecto:** Biomechanics Final Project, NTUST  
**Título de trabajo en inglés:** Biomechanical comparison of squats with barbell only and barbell plus plates  
**Versión:** 0.2  
**Fecha:** 11 de diciembre de 2026  
**Responsable de coordinación:** Esteban Gómez  
**Estado:** existen videos y una extracción preliminar con YOLO. La calibración métrica, el procesamiento final y la dinámica no están cerrados.

## 1 Propósito y reglas de uso

Esta ficha reúne los datos y las definiciones comunes para continuar el proyecto entre los chats 00 y 02–07. Cada chat debe partir de esta versión y devolver sus decisiones, resultados y pendientes para incorporarlos aquí.

La ficha distingue lo observado en los archivos, lo comunicado por el usuario y las propuestas de trabajo. No constituye una reproducción literal completa del chat 02. La distribución por chats y las definiciones todavía abiertas conservan su condición de propuestas.

| Estado | Significado |
| --- | --- |
| Confirmado | Dato comunicado por el usuario o exigido por la consigna. |
| Verificado en archivo | Contenido comprobado en la consigna, el ZIP o el CSV. No implica validación experimental del método. |
| Preliminar | Resultado o delimitación que necesita revisión antes del análisis final. |
| Propuesto | Convención o método de trabajo que todavía debe cerrarse en el chat correspondiente. |
| Pendiente | Falta el dato, una decisión o una comprobación. |

**Reglas comunes**

- No completar datos desconocidos con valores supuestos sin identificarlos y justificar su uso.
- No presentar un ángulo bruto de YOLO como resultado filtrado, ni una fuerza del modelo como fuerza medida.
- Mantener separados los datos originales, las correcciones y los resultados de cada etapa.
- Registrar versiones, unidades, parámetros y archivos de entrada de cada resultado.
- Una modificación del seguimiento o de la calibración debe propagarse a todas las etapas posteriores de ambas condiciones.

## 2 Objetivo y alcance vigente

Comparar la cinemática y las fuerzas de reacción y momentos articulares netos estimados durante sentadillas en dos condiciones de carga externa.

| Elemento | Definición actual | Estado |
| --- | --- | --- |
| Actividad | Sentadilla bilateral, descenso y ascenso | Confirmado |
| Condición A | Barra sola, identificador `barra_sola`. Carga externa de 20 kg | Confirmado por el usuario |
| Condición B | Barra de 20 kg y dos discos de 15 kg, identificador `barra_con_discos`. Carga externa de 50 kg | Confirmado por el usuario |
| Masa del participante | 77 kg | Confirmado por el usuario |
| Distancia cámara–sujeto | 2 m para el montaje | Confirmado por el usuario |
| Repeticiones delimitadas | 6 en A y 5 en B | Verificado en CSV, ventanas preliminares |
| Seguimiento | YOLO Pose con OpenCV y ONNX Runtime | Verificado en ZIP |
| Requisito del modelo | Modelo dinámico 2D de al menos tres segmentos corporales | Confirmado por consigna |
| Resultados cinemáticos principales | Flexión de rodilla; cadera e inclinación del tronco cuando se valide el seguimiento del hombro | Alcance de trabajo condicionado por la calidad |
| Resultados cinéticos | Fuerzas de reacción y momentos articulares netos del modelo | Requeridos; pendientes |

**La comparación vigente sustituye la propuesta inicial sin carga, carga leve y carga pesada. Barra sola tiene carga externa: no se debe etiquetar como sentadilla sin peso.** La carga externa aumenta **30 kg** con los discos. La masa total del participante más la carga es de **97 kg** en A y **127 kg** en B.

No se presupone que ambas grabaciones tengan idéntica profundidad, velocidad, posición de cámara o fatiga. Esas diferencias deben comprobarse e informarse. Las repeticiones de un mismo participante no se tratarán como participantes independientes.

## 3 Archivos y trazabilidad

**Carpeta de trabajo del usuario comunicada en el contexto recuperado**

`C:\Users\Esteban Gomez\Desktop\NTUST\Biomechanics\Term Project`

| Archivo | Función | Estado |
| --- | --- | --- |
| `IMG_2006.mp4` | Video de barra sola | Identificado; metadatos técnicos por comprobar |
| `IMG_2008.mp4` | Video de barra con discos | Identificado; metadatos técnicos por comprobar |
| `YOLO_OpenCV_Sentadillas.zip` | Paquete actual de extracción | Contenido inspeccionado, revisión guardada 1 |
| `sentadilla_opencv.py` | Script presente en el paquete actual | Nombre y lógica verificados |
| `yolov8n-pose.onnx` | Modelo de pose utilizado por el script | Presente en ZIP |
| `Ventanas_repeticiones_sentadilla.csv` | Inicio, fondo y fin aproximados de 11 repeticiones | Contenido verificado; delimitación preliminar |
| `Cinematica_preliminar_YOLO_sentadilla.csv` | Coordenadas en píxeles, confianzas y flexión bruta de rodilla izquierda | Existe una versión preliminar; también es salida del script |
| `IMG_2006_yolo.mp4` y `IMG_2008_yolo.mp4` | Nombres de las salidas de video anotado | Definidos por el paquete; no se ejecutaron nuevamente al crear esta ficha |
| `Term Project.docx` | Requisitos del profesor | Leído para esta ficha |

El paquete inspeccionado contiene `sentadilla_opencv.py`; el nombre `squat_opencv.py` citado en otro intercambio no se adopta como nombre canónico. Si existe una modificación local con ese nombre, debe registrarse como otra revisión y compararse antes de sustituir la versión actual.

Hay referencias previas a conteos distintos de fotogramas. El README menciona 748, pero esta ficha no lo certifica como salida de una ejecución nueva. El conteo definitivo debe obtenerse del CSV y del registro de ejecución, agrupado por video y repetición. No fijar 741 o 748 sin esa comprobación.

**Precaución temporal:** el script concatena en cada video anotado los cuadros de las ventanas seleccionadas. Los descansos entre repeticiones desaparecen. El tiempo del análisis debe conservarse desde `fotograma` y `tiempo_s` del video original, no desde la posición temporal del video anotado.

## 4 Ventanas preliminares de las repeticiones

Fuente: `Ventanas_repeticiones_sentadilla.csv`, método declarado `revision_visual_preliminar`. El CSV registra 30 FPS. Esto no sustituye la comprobación del FPS real y de los tiempos de presentación de los videos originales.

| Video | Condición | Repetición | Inicio aproximado s | Fondo aproximado s | Fin aproximado s |
| --- | --- | --- | --- | --- | --- |
| IMG_2006.mp4 | barra_sola | 1 | 6.50 | 7.75 | 9.00 |
| IMG_2006.mp4 | barra_sola | 2 | 10.50 | 11.75 | 13.00 |
| IMG_2006.mp4 | barra_sola | 3 | 14.00 | 15.00 | 16.00 |
| IMG_2006.mp4 | barra_sola | 4 | 17.00 | 18.00 | 19.25 |
| IMG_2006.mp4 | barra_sola | 5 | 20.25 | 21.50 | 22.50 |
| IMG_2006.mp4 | barra_sola | 6 | 23.75 | 24.75 | 25.75 |
| IMG_2008.mp4 | barra_con_discos | 1 | 8.25 | 9.50 | 10.75 |
| IMG_2008.mp4 | barra_con_discos | 2 | 11.25 | 12.25 | 13.50 |
| IMG_2008.mp4 | barra_con_discos | 3 | 14.00 | 15.00 | 16.25 |
| IMG_2008.mp4 | barra_con_discos | 4 | 16.75 | 18.00 | 19.00 |
| IMG_2008.mp4 | barra_con_discos | 5 | 19.75 | 20.75 | 21.75 |

Revisar inicio, transición y fin con la trayectoria y el video. El script usa inicio y fin para extraer cuadros; el tiempo de fondo es una referencia visual y no interviene en la selección del script actual. Registrar cada corrección sin borrar las ventanas iniciales. Antes de filtrar, asegurar margen temporal suficiente o documentar el tratamiento de bordes.

## 5 Extracción actual del chat 02

| Parámetro | Valor inspeccionado |
| --- | --- |
| Modelo | YOLOv8n Pose, `yolov8n-pose.onnx` |
| Motor de inferencia | ONNX Runtime, CPU según el README |
| Lectura y anotación | OpenCV |
| Entrada del modelo | 640 × 640, manteniendo proporciones mediante padding |
| Umbral de persona | `score > 0.25`, además de restricciones de caja y posición |
| Umbral de los puntos para flexión de rodilla | Cada punto de cadera, rodilla y tobillo izquierdos con confianza `>= 0.50` |
| Lado usado para el ángulo y la etiqueta de calidad | Izquierdo |
| Lados almacenados | Izquierdo y derecho |
| Puntos guardados | Hombro, cadera, rodilla y tobillo de ambos lados |
| Coordenadas guardadas | Píxeles del cuadro original, después de deshacer escala y padding de la entrada del modelo |
| Tiempo del script | `fotograma / FPS` obtenido por OpenCV; índice de fotograma desde 0 |
| Región de interés | Recorte horizontal equivalente a x = 315–605 sobre ancho de referencia de 910 píxeles, escalado al ancho de entrada |
| Calidad calculada | `confianza_suficiente` o `revisar`, basada en la disponibilidad del ángulo de rodilla izquierda |
| Valor angular mostrado | Flexión 2D de rodilla izquierda, en grados, sin filtrar |

La región de interés está configurada para estas grabaciones. No reutilizarla automáticamente en una grabación con otro encuadre. La selección automática de la persona y el lado anatómico deben revisarse visualmente.

**Hombro ocluido:** el paquete distingue en amarillo la estimación del hombro izquierdo en la condición con discos. Ese marcador no demuestra que el punto sea fiable. La etiqueta `confianza_suficiente` de la pierna no valida el hombro, el tronco ni el modelo dinámico.

Los índices exportados por el script son hombro izquierdo/derecho 5/6, cadera 11/12, rodilla 13/14 y tobillo 15/16. Talón y antepié no forman parte de los puntos exportados. No derivar un ángulo de tobillo que requiera orientación del pie sin añadir referencias válidas.

**Dependencias declaradas por el paquete**

```text
numpy>=1.26,<3
opencv-python-headless==4.11.0.86
onnxruntime==1.23.2
```

Registrar aparte las versiones realmente instaladas en el equipo. El script se puede ejecutar según el README con `python sentadilla_opencv.py` y, cuando los videos estén en otra carpeta, con `--videos-dir`. Esto describe el procedimiento existente; no certifica una ejecución nueva.

## 6 Convenciones de datos y ángulos

### 6.1 Datos originales verificados

- Píxeles: `u` crece hacia la derecha y `v` hacia abajo de la imagen.
- Coordenadas: sufijo `_x_px` o `_y_px`; confianza por punto almacenada por separado.
- Tiempo: segundos desde el inicio del video original.
- Identificadores `video`, `condicion`, `repeticion` y `fotograma` deben conservarse en todas las tablas derivadas.
- Un cuadro no detectado mantiene su instante y valores faltantes. No comprimir la escala temporal al eliminar filas.

La flexión bruta del script es:

`a = hip − knee`, `b = ankle − knee`

`flexion_knee_deg = 180 − degrees(atan2(abs(a_x*b_y − a_y*b_x), dot(a,b)))`

La rodilla extendida se aproxima a 0°. Esta definición es una magnitud sin signo que se conserva como referencia del script, no una validación de precisión anatómica.

### 6.2 Convenciones propuestas para las etapas siguientes

| Elemento | Convención de trabajo | Cierre |
| --- | --- | --- |
| Unidades | m, kg, s, rad; grados solo para tablas y gráficos | Chats 03–06 |
| Coordenadas métricas | `X = s_x*(u-u0)`; `Y = s_y*(v0-v)`; X a la derecha de imagen, Y arriba | Chat 03, tras calibración |
| Escala | `s_x`, `s_y` en m/píxel; una escala común solo con justificación geométrica | Chat 03 |
| Origen | Punto fijo identificado y documentado por video | Chat 03 |
| Referencia anatómica | No equiparar automáticamente derecha de imagen con anterior del sujeto | Chats 03–04 |
| Ángulo absoluto de segmento | `atan2(ΔY, ΔX)` con los extremos y su orden registrados | Chat 04 |
| Flexión final de rodilla | Recalcular con posiciones filtradas, manteniendo el cero de extensión | Chat 04 |
| Cadera y tronco | Cero, signos y puntos anatómicos por fijar después de validar hombro | Chat 04 |
| Momento sagital | Propuesta: positivo antihorario en X–Y; registrar además si representa acción proximal o distal | Chats 05–06 |

**Tres capas distintas:** 1) ángulo bruto del CSV original; 2) ángulo calculado desde coordenadas filtradas, que la consigna llama posición angular antes del ajuste; 3) ángulo suavizado por el polinomio. No usar la primera capa en lugar de la segunda al comprobar el requisito del profesor.

## 7 Modelo biomecánico por cerrar en el chat 05

Propuesta base heredada del planteamiento: modelo sagital de segmentos rígidos con tres segmentos equivalentes, bajo simetría bilateral.

| Segmento equivalente | Representación | Información necesaria |
| --- | --- | --- |
| HAT | Cabeza, brazos y tronco completos | Masa, centro de masa, inercia y postura relativa de brazos |
| Muslos | Muslo izquierdo y derecho agrupados | Longitud, masas, centros de masa e inercias |
| Piernas | Shanks izquierdo y derecho agrupados | Longitud, masas, centros de masa e inercias |
| Carga externa | Barra de 20 kg y, en B, dos discos de 15 kg | Posición de su centro de masa y tratamiento de su inercia |

El HAT no se cuenta dos veces. La agrupación de ambos lados exige justificar cinemática y reparto simétricos. Si se combina HAT y carga como un sólido equivalente, se deben recalcular su centro de masa e inercia y comprobar que la carga y los brazos permanecen suficientemente fijos respecto al tronco. Si no se cumple, revisar la representación del sistema superior.

La cinemática actual de la pierna no basta para afirmar que el HAT esté validado. El seguimiento del hombro, su oclusión por discos y la definición antropométrica del HAT son bloqueos para cerrar la dinámica del cuerpo superior.

**Ruta dinámica pendiente de elección:**

- Con fuerzas externas medidas: documentar sensores, componentes, centro de presión, sincronización y modelo de contacto.
- Solo con video: proponer al profesor dinámica de arriba abajo desde HAT más carga. Las resultantes por pierna requieren simetría explícita; no se miden directamente con una sola cámara.

Un modelo que termine en el tobillo no proporciona por sí mismo orientación del pie ni distribución medida de presión plantar. Si se añade un segmento pie, actualizar sus referencias, masas e inercias y los requisitos de contacto.

## 8 Cadena de procesamiento y criterios de cierre

| Etapa | Entrada | Salida y comprobación necesaria | Estado actual |
| --- | --- | --- | --- |
| Extracción | Videos originales y ventanas | Puntos, confianza, fotogramas y video de revisión con la misma implementación en A y B | Paquete inspeccionado; ejecución definitiva pendiente de registro |
| Control de calidad | Puntos y cuadros originales | Informe de oclusiones, lado, saltos y longitudes aparentes; lista de cuadros corregidos/excluidos | Pendiente |
| Calibración | Referencia geométrica y video | Coordenadas métricas, origen, escala y justificación del plano | Pendiente |
| Filtrado | Series con tiempos consistentes | Posiciones filtradas y comparación con originales; corte, orden y bordes documentados | Pendiente |
| Cinemática angular | Posiciones filtradas | Ángulos absolutos y relativos con signos y unidades definidos | Pendiente como análisis final |
| Ajuste polinómico | Trayectorias angulares antes del ajuste | Polinomios, grado y error; comparación gráfica antes/después | Pendiente |
| Derivadas | Polinomios en tiempo físico | Velocidades y aceleraciones angulares; trayectoria y aceleración de cada centro de masa | Pendiente |
| Dinámica inversa | Cinemática, antropometría y cierre de fuerzas externas | Fuerzas de reacción y momentos netos, con diagramas y unidades | Pendiente |
| Comparación | Repeticiones válidas de A y B | Curvas y medidas descriptivas por condición, sin tratar repeticiones como sujetos independientes | Pendiente |

El Butterworth de doble pasada es una propuesta de procesamiento, todavía no una operación realizada por el script de extracción. Deben seleccionarse y justificarse frecuencia de corte, orden por pasada y corte efectivo. No se congela una frecuencia ni un grado polinómico antes de examinar los datos.

Revisar huecos y tiempos antes de filtrar. Interpolar solo huecos breves bajo una regla documentada; no completar oclusiones largas como si fueran mediciones. Conservar margen fuera de cada repetición cuando sea posible y no filtrar a través de saltos entre ventanas concatenadas.

Comparar polinomios por ajuste, forma y estabilidad de sus derivadas. Si se normaliza el tiempo a `τ = (t-t0)/T`, aplicar `dθ/dt = (dθ/dτ)/T` y `d²θ/dt² = (d²θ/dτ²)/T²`. Normalizar a 0–100 % para comparar curvas solo después de conservar el tiempo físico necesario para dinámica.

La dinámica empleará `ΣF = m*a_COM` y `ΣM_COM = I*α`, con diagramas y signos coherentes. No basta con derivar ángulos: hay que incluir aceleraciones lineales de centros de masa y cargas externas. Verificar primero un caso estático y consistencia de unidades y acción–reacción; esa comprobación interna no equivale a validación experimental.

## 9 Datos pendientes que bloquean resultados cuantitativos

| Dato o decisión | Estado y acción necesaria |
| --- | --- |
| Identidad del participante y correspondencia entre videos | Registrar si se trata del mismo participante y las características necesarias del protocolo |
| Medidas segmentarias | Registrar las longitudes del participante. La masa corporal de 77 kg ya está confirmada |
| Escala métrica | Convertir de píxeles a metros usando una longitud conocida visible en el plano del movimiento o una cámara calibrada con geometría del plano verificada |
| Metadatos originales | Confirmar resolución, FPS, orientación, duración y estabilidad de la base temporal |
| Posición de cámara y plano | Distancia cámara–sujeto reportada de 2 m. Comprobar comparabilidad entre tomas, perspectiva y movimiento fuera del plano |
| Hombro y carga | Validar o corregir puntos ocluidos y localizar la carga para el sistema superior |
| Tablas antropométricas | Elegir la referencia y registrar masas, COM e inercias de cada segmento |
| Contacto y fuerzas externas | Confirmar disponibilidad de medición y método dinámico aceptado |
| Repeticiones incluidas | Validar ventanas y criterios de inclusión/exclusión, manteniendo registro de las 6 y 5 iniciales |
| Parámetros de procesamiento | Seleccionar filtro, regla de huecos y polinomios con criterios comunes para A y B |

Se puede avanzar con revisión y curvas angulares preliminares sin escala métrica, siempre indicando sus límites geométricos. Los resultados dinámicos finales requieren cerrar los datos y supuestos anteriores.

## 10 Organización entre chats

La siguiente distribución se recuperó como propuesta de trabajo; las asignaciones de personas y el cierre de cada bloque todavía deben registrarse.

| Chat | Responsabilidad | Entrega a la siguiente etapa |
| --- | --- | --- |
| 00 Coordinación | Mantener ficha, alcance, datos y cambios | Versión vigente y decisiones abiertas |
| 02 YOLO y extracción | Videos, modelo, puntos, confianza y revisión de detecciones | CSV original, revisión visual, metadatos y registro de ejecución |
| 03 Calibración y filtrado | Escala, ejes, tiempos, huecos y filtro | Coordenadas métricas filtradas y parámetros |
| 04 Cinemática y polinomios | Ángulos, ajustes y derivadas | Curvas, coeficientes, errores y convenciones |
| 05 Modelo 2D | Segmentos, antropometría, COM, inercias y diagramas | Modelo cerrado y parámetros con fuentes |
| 06 Dinámica inversa | Fuerzas, momentos y comprobaciones | Resultados dinámicos y sensibilidad |
| 07 Resultados y presentación | Comparación, figuras, interpretación y exposición | Informe y material final en inglés |

Cada entrega debe indicar versión de esta ficha, entradas exactas, parámetros, unidades, archivos producidos, comprobaciones y pendientes. Un resultado no verificado permanece como preliminar.

## 11 Entregables finales y criterio de comparación

1. Descripción de las dos condiciones y masas reales.
2. Esquema dinámico 2D con al menos tres segmentos y fuerzas externas definidas.
3. Trayectorias articulares, calibración y revisión de seguimiento.
4. Justificación del filtro y gráficos de su efecto.
5. Ángulos antes del ajuste y polinomios superpuestos, con errores y grado.
6. Velocidades, aceleraciones y tratamiento de centros de masa.
7. Fuerzas de reacción y momentos articulares netos estimados para las articulaciones del modelo cerrado.
8. Comparación de curvas, picos y tiempos entre condiciones, con dispersión entre repeticiones y limitaciones.
9. Explicación de cada etapa por los integrantes, como exige la consigna.

No interpretar automáticamente un mayor momento como lesión ni convertir una reacción neta en fuerza de contacto óseo o fuerza muscular individual. No afirmar que todos los momentos aumentarán con los discos: eso debe surgir del análisis y de la estrategia de movimiento observada.

## 12 Próxima entrega concreta

**Cerrar la escala métrica y preparar el modelo 2D del chat 05.** El capítulo 04 entrega curvas y derivadas angulares preliminares. El modelo parte de las masas confirmadas en la sección 2 y requiere las longitudes segmentarias y una representación del sistema superior.

No considerar cerrado el proyecto al obtener el video anotado o la flexión de rodilla: son entradas del análisis final.

## 13 Fuentes y control de versión

Fuentes consultadas para esta versión:

- Datos comunicados por Esteban Gómez el 11 de diciembre de 2026. Participante de 77 kg, barra de 20 kg, dos discos de 15 kg y distancia cámara–sujeto de 2 m.
- `Term Project.docx`: requisitos del profesor, leído desde la copia del proyecto.
- `YOLO_OpenCV_Sentadillas.zip`: revisión guardada 1; inspección del código, README, dependencias, modelo y ventanas. No se ejecutó nuevamente el detector en esta tarea.
- `Ventanas_repeticiones_sentadilla.csv`: 11 filas de ventanas y etiquetas de condición, contrastadas con el archivo dentro del ZIP.
- `Cinematica_preliminar_YOLO_sentadilla.csv`: consulta del esquema y datos preliminares disponibles. No se certificó su conteo final ni su equivalencia con una ejecución nueva.
- Contexto recuperado del trabajo de diciembre sobre los dos videos, la carpeta de Windows y la propuesta de reparto entre chats.
- Propuesta anterior de noviembre: usada únicamente como antecedente para el modelo de tres segmentos, no como definición vigente de las cargas.

**Identificación de los archivos inspeccionados**

```text
model_file = yolov8n-pose.onnx
model_sha256 = 04f6d2416266f2aba6c5ba8b26de33ed9eba3279f972ac02e33f9f1366547586
script_file = sentadilla_opencv.py
script_sha256 = caf036b0ad852bc864841d9f9de538e60a4c1bc4f11c3c15bdb41f2414bc9eb7
```

| Versión | Fecha | Cambio |
| --- | --- | --- |
| 0.1 | 2026-12-11 | Ficha inicial con comparación barra sola/barra con discos, 11 ventanas preliminares, paquete actual inspeccionado, convenciones y pendientes separados, y reparto propuesto por chats |
| 0.2 | 2026-12-11 | Masas y distancia de grabación confirmadas por el usuario. Cargas por condición y requisitos de escala actualizados |

Para actualizar: conservar este archivo como documento maestro, aumentar la versión interna y registrar qué dato cambió y con qué evidencia. No convertir un punto pendiente en confirmado sin registrar su fuente.
