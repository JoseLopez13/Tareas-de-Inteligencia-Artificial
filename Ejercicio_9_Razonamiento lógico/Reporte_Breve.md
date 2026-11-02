# Reporte Breve: Encadenamiento en la Biblioteca

**1. ¿Por qué Becario(Ana) sale en el encadenamiento hacia adelante de AccesoNoche(Ana) y no en el de hacia atrás?**
Esto sucede por la diferencia en cómo buscan los algoritmos. El encadenamiento hacia adelante es guiado por los datos (*data-driven*); básicamente agarra los hechos iniciales y dispara a ciegas todas las reglas que hagan match hasta que ya no pueda inferir nada nuevo. Como Ana tiene los hechos `Estudiante` y `TieneCredencial`, la regla `R_beca` se activa automáticamente y genera `Becario(Ana)`. En cambio, el encadenamiento hacia atrás es guiado por la meta (*goal-driven*). Solo evalúa las reglas que le sirven para llegar a su objetivo final (`AccesoNoche`). Como la regla de becario no es un requisito para entrar a la biblioteca, el algoritmo simplemente la ignora para no hacer trabajo de más.

**2. ¿Por qué hacia atrás prueba R_miembro_est al buscar Miembro(Marta), si Marta es profesora?**
Porque el algoritmo procesa las reglas estrictamente en el orden en que están escritas en la Base de Conocimiento (de arriba hacia abajo). Cuando necesita demostrar el objetivo `Miembro(Marta)`, la primera regla que se encuentra en la lista es `R_miembro_est`. El algoritmo no "sabe" por arte de magia qué rol tiene Marta; simplemente intenta unificarla como estudiante, se da cuenta de que el hecho `Estudiante(Marta)` no existe, falla, corta ese camino y entonces pasa a probar la segunda regla disponible (`R_miembro_prof`), donde por fin tiene éxito.

**3. Si se añade el hecho TieneCredencial(Luis) y se vuelve a preguntar AccesoNoche(Luis), ¿qué átomos nuevos aparecen y la consulta queda probada?**
Lo comprobé modificando el arreglo de hechos iniciales en el programa. Al agregar `TieneCredencial(Luis)`, el sistema ahora sí logra satisfacer las premisas de las reglas para estudiantes. Los átomos nuevos que aparecen generados en el encadenamiento hacia adelante son tres: 
- `Miembro(Luis)`
- `Becario(Luis)` 
- `AccesoNoche(Luis)`

Al volver a evaluar la consulta `AccesoNoche(Luis)` con el encadenamiento hacia atrás, la consulta **SÍ queda probada exitosamente**, ya que ahora puede recorrer todo el camino de la regla de acceso sin atorarse.