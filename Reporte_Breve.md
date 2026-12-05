## ¿Qué clases detectó YOLO en las fotos de Ultralytics y cuáles en la tuya?

En las imágenes de ejemplo de Ultralytics evaluadas con `yolov8n.pt`, el modelo identificó clases cotidianas del conjunto COCO: en `zidane.jpg` detectó **2 personas** (`person`, confianzas de 0.84 y 0.80) y **1 corbata** (`tie`, 0.30); en `bus.jpg` detectó **1 autobús** (`bus`, 0.87) y **4 personas** (`person`, tres visibles con más de 0.83 y una parcialmente oculta con 0.29). En mi propia imagen (`messi.jpg`, 671×457 px), la ejecución por CLI detectó **8 personas** (`person`), **1 balón deportivo** (`sports ball`), **1 coche** (`car`) y **1 guante de béisbol** (`baseball glove`), mientras que la inferencia directa en Python detectó **8 personas** y **1 balón deportivo**.

## ¿Algún objeto evidente de tu foto no salió etiquetado? ¿Por qué podría pasar?

Sí, elementos evidentes como la **portería**, los **tacos**, las **camisetas** o los **espectadores en las gradas** no fueron etiquetados. Esto ocurre principalmente por:

* **Clases fuera de COCO:** El modelo base `yolov8n.pt` solo reconoce 80 categorías; no incluye porterías, calzado ni uniformes.
* **Tamaño y resolución:** Al reescalar la imagen a `448x640`, los objetos lejanos o pequeños (como el público) pierden detalle y no activan detecciones.
* **Oclusión y umbral de confianza:** Los jugadores superpuestos o recortados reducen la certeza del modelo. Si la probabilidad queda por debajo del umbral por defecto (`conf=0.25`), la caja se descarta (y, a la inversa, ese umbral bajo permite que se cuelen falsos positivos del fondo como `car` o `baseball glove`).

## ¿La predicción de la celda CLI y la de `model(...)` coinciden sobre tu misma imagen?

Coinciden en los elementos principales (**8 personas** y **1 balón deportivo**), pero difieren en dos detecciones marginales: la CLI con `yolov8n.pt` reportó **1 coche** y **1 guante de béisbol**, mientras que `model('messi.jpg')` en Python los omitió. Esto sucede porque justo antes de llamar a `model(...)` se ejecutó un entrenamiento de 3 épocas con `coco128.yaml`, modificando ligeramente los pesos en memoria y haciendo que esos falsos positivos cayeran por debajo del umbral de confianza de `0.25`. Con exactamente los mismos pesos y parámetros, ambos métodos producen el mismo resultado.