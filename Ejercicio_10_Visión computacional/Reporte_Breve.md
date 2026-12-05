## ¿Qué clases detectó YOLO en las fotos de Ultralytics y cuáles en la tuya?

En las imágenes de ejemplo de Ultralytics evaluadas con `yolov8n.pt`, el modelo identificó clases cotidianas del conjunto COCO: en `zidane.jpg` detectó **2 personas** (`person`, confianzas de 0.84 y 0.80) y **1 corbata** (`tie`, 0.30); en `bus.jpg` detectó **1 autobús** (`bus`, 0.87) y **4 personas** (`person`, tres visibles con más de 0.83 y una parcialmente oculta con 0.29). En mi propia imagen (`messi.jpg`), la ejecución por Python detectó **8 personas** (`person`), **1 balón** (`sports ball`), **1 coche** (`car`) y **1 guante de béisbol** (`baseball glove`), mientras que CLI detectó **8 personas** y **1 balón**.

## ¿Algún objeto evidente de tu foto no salió etiquetado? ¿Por qué podría pasar?

Sí, elementos evidentes como los **tacos**, las **camisetas** o los **espectadores en las gradas** no fueron etiquetados. Esto ocurre principalmente por:

* **Clases fuera de COCO:** El modelo base `yolov8n.pt` solo reconoce 80 categorías; no incluye porterías, calzado ni uniformes.
* **Tamaño y resolución:** Al reescalar la imagen a `448x640`, los objetos lejanos o pequeños (como el público) pierden detalle y no activan detecciones.
* **Oclusión y umbral de confianza:** Los jugadores superpuestos o recortados reducen la certeza del modelo. Si la probabilidad queda por debajo del umbral por defecto (`conf=0.25`), la caja se descarta (y, a la inversa, ese umbral bajo permite que se cuelen falsos positivos del fondo como `car` o `baseball glove`).

## ¿La predicción de la celda CLI y la de `model(...)` coinciden sobre tu misma imagen?

Coinciden en los elementos principales (**8 personas** y **1 balón deportivo**), pero difieren en dos detecciones marginales: la celda **CLI** con `yolov8n.pt` detectó únicamente los objetos reales de la escena, mientras que en **Python** (`model(...)`) se colaron dos falsos positivos (**1 coche** y **1 guante de béisbol**). Esto ocurre porque justo antes de llamar a `model(...)` se ejecutó un entrenamiento corto de 3 épocas con `coco128.yaml`, lo que alteró ligeramente los pesos en memoria e hizo que esas dos etiquetas erróneas superaran el umbral de confianza de `0.25`. Con exactamente los mismos pesos y parámetros, ambos métodos producen el mismo resultado.