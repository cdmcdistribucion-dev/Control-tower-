# Control Tower de viajes

Tablero de viajes del día (salidos, en curso, pendientes y clientes pendientes), publicado con GitHub Pages.

- build.py lee la planilla "SIC Liberación CDM" (pestañas Salida, 4-50 y 3-30-8) y genera data.json.
- .github/workflows/actualizar.yml corre build.py cada 10 minutos (de 3 a 20 h, hora Argentina) y guarda el data.json nuevo.
- index.html muestra los datos y se refresca solo cada 2 minutos. La sección "Clientes para Ventas" lista número de cliente y razón social por reparto, y permite descargarlos en Excel (CSV) o copiarlos para pegar en un mail.

La página es pública: muestra número de cliente, razón social y localidad, pero no importes ni comentarios.
