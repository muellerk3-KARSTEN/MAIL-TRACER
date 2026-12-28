# MailTrace {FASSUNG}: Manual

MailTrace lee correos de tu ordenador, permite buscar en ellos y en sus adjuntos, y reúne lo que va junto: expedientes, compromisos, contradicciones, asuntos pendientes. No modifica nada en los originales, no envía nada y no se conecta a ningún servidor. **Enviar y recibir llegará en una etapa posterior.** Hasta entonces, Thunderbird sigue siendo tu programa de correo.

## Primer inicio

**Windows 10 y 11**

1. Haz clic derecho en el archivo ZIP y elige **Extraer todo**.
2. En la carpeta extraída, haz doble clic en **MailTrace starten.bat**. Si Windows avisa de que protegió tu PC, pulsa **Más información** y **Ejecutar de todas formas**. El aviso aparece porque el programa no tiene una firma comprada.

**Linux** (64 bits, glibc 2.28 o posterior: Debian 10+, Ubuntu 20.04+, Mint 20+, Fedora 29+)

1. Descomprime `MailTrace-{FASSUNG}-Linux.tar.gz`.
2. Ejecuta **mailtrace.sh** en la carpeta. **Menüeintrag anlegen.sh** añade MailTrace al menú de aplicaciones. Funciona mejor con Chrome o Chromium, en su propia ventana; si no están, se abre el navegador predeterminado.

Después pulsa [[Mit Beispielmails ausprobieren]]. 16 correos inventados muestran lo que sabe hacer el programa. Si algo falla, ejecuta **Selbsttest** en la misma carpeta: comprueba el ordenador con correos inventados y dice dónde está el problema.

![Inicio](bilder/01-einstieg.webp)

## Importar tus correos

**Desde Thunderbird**

1. Asegúrate de que Thunderbird guarda los correos en el ordenador: clic derecho en la cuenta, **Configuración**, **Sincronización y almacenamiento**, y activa la opción de conservar los mensajes en este equipo. Después descarga los mensajes para trabajar sin conexión desde el menú **Archivo**. Sin este paso, Thunderbird suele tener solo los encabezados.
2. Es mejor cerrar Thunderbird para que no mueva nada durante la importación.
3. En MailTrace pulsa [[Mails einlesen]] y marca las cuentas que quieras. **Nada está marcado de antemano.** Luego [[Weiter]].
4. Indica si los correos son privados o del trabajo, elige una contraseña y pulsa [[Anlegen und einlesen]]. La contraseña no se puede restablecer.

Puedes leer y buscar mientras se importa. Puedes parar en cualquier momento; la próxima vez continúa en el mismo punto. Más tarde, [[Nach neuen Mails sehen]] trae solo lo nuevo.

**Desde Outlook:** MailTrace lee archivos PST, OST y MSG si le indicas su carpeta. Está **en pruebas**: comprobado con archivos de ejemplo ajenos, todavía no con un buzón real. Las carpetas dañadas se notifican y se omiten, igual que las citas y los contactos. El correo se reconstruye; el original sigue siendo el archivo de Outlook.

**Desde Gmail:** en **Google Takeout** selecciona solo Gmail y descárgalo. El ZIP contiene un archivo MBOX; indica su carpeta en MailTrace. Las etiquetas se conservan.

**Archivos sueltos** (EML, MBOX): arrástralos a la ventana.

**Correo del trabajo:** impórtalo solo cuando tu empresa lo haya autorizado. MailTrace pide entonces una contraseña y una nota sobre quién lo autorizó y cuándo, y lo guarda por separado.

## Buscar

Basta con escribir palabras. MailTrace busca también sus formas y dice cuáles debajo del campo de búsqueda.

| Entrada | Encuentra |
|---|---|
| `contrato` | contrato, contratos; los acentos no importan |
| `=contrato` | solo esta palabra exacta |
| `contrato~` | también con erratas: una desde 4 letras, dos desde 8 |
| `contrato*` | todo lo que empieza así |
| `*contrato*` | también dentro de una palabra, como subcontrato |
| `"uno de julio"` | exactamente esta frase |
| `aviso CERCA/5 plazo` | ambas palabras, con 5 como máximo en medio |
| `contrato ruiz` | deben aparecer las dos |
| `contrato OR póliza` | una de las dos |
| `contrato NOT borrador` o `contrato -borrador` | sin borrador |
| `(rosas OR feria) fecha:2025` | los paréntesis agrupan |

**AND, OR, NOT, CERCA** van en mayúsculas.

### Todos los campos

| Campo | Ejemplo | Significado |
|---|---|---|
| `asunto:` `cuerpo:` `cita:` `signatur:` | `cuerpo:aviso` | solo en esa parte; `cuerpo:` es lo escrito por el remitente, sin citas |
| `adjunto:` `archivo:` `tipo:` | `tipo:pdf adjunto:informe` | contenido, nombre del archivo, clase |
| `de:` `para:` `cc:` `bcc:` `participante:` | `de:"petra lind"` | nombre o dirección |
| `dominio:` | `dominio:empresa.example` | todas las direcciones de esa empresa, también subdominios |
| `fecha:` `recibido:` | `fecha:2024-01..2024-06` | día, mes, año o intervalo; también `hoy`, `ayer`, `ultimos-30`, `>=2024-05` |
| `plazo:` `evento:` | `plazo:2025-07` | plazos y fechas mencionados en el texto |
| `importe:` | `importe:500..900`, `importe:>=1000usd` | importes en cualquier formato |
| `numero:` | `numero:VN20241187` | números de contrato, factura y cliente, IBAN; los separadores no importan |
| `tamano:` | `tamano:>5mb` | tamaño del correo |
| `cuenta:` `carpeta:` `etiqueta:` | `carpeta:Archivo` | dónde está guardado |
| `tema:` | `tema:calefacción` | conversaciones en las que esta palabra es característica |
| `tiene:` | `tiene:compromiso` | adjunto, pregunta, plazo, importe, numero, cc, bcc, etiqueta, expediente, compromiso, peticion, decision, retirada, cumplimiento, pendiente, contradiccion |
| `es:` | `es:sinrespuesta` | leido, noleido, destacado, enviado, recibido, boletin, respondido, sinrespuesta, duplicado, desaparecido, ilegible, defectuoso |
| `prueba:` | `prueba:indicio` | grado de certeza de la relación con el expediente: probado, indicio, confirmado |
| `conversacion:` `expediente:` `relacion:` | | los pone el programa cuando pulsas una relación |

Útil: `es:enviado tiene:pregunta es:sinrespuesta` muestra tus preguntas sin respuesta. `tiene:compromiso tiene:pendiente de:ruiz` muestra compromisos de Ruiz de los que no se encontró cumplimiento.

### Búsqueda gráfica

[[Grafisch]], junto al campo de búsqueda, abre la misma búsqueda en forma de bloques. Puedes cambiar entre las dos en cualquier momento.

![Búsqueda gráfica](bilder/06-grafisch.webp)

### Cuando algo es incierto

Sin reconocimiento de texto, MailTrace no puede leer un adjunto escaneado. En ese caso no afirma que no aparece, sino que dice en cuántos correos no se sabe. [[Ansehen]] muestra justo esos.

**Reconocimiento de texto:** si el programa libre Tesseract está instalado en el ordenador, el apartado de mantenimiento en [[Einstellungen]] lee los escaneos. No viene incluido porque el paquete sería muchas veces mayor.

### Guardar y comparar búsquedas

- [[Suche speichern]] crea a la izquierda una carpeta que se llena sola.
- [[Vergleichen]] recuerda una búsqueda. Después de la siguiente ves qué correos son nuevos y cuáles faltan.
- [[Als Tabelle ausgeben]] escribe los resultados para Excel.

## Expedientes

Un expediente reúne correos sobre el mismo asunto, aunque cambien el título, el remitente o la cuenta.

![Expediente](bilder/13-vorgang.webp)

**Probado** significa que una referencia de respuesta, el mismo número o el mismo archivo une los correos. Dos rasgos menos seguros también unen correos, pero se marcan como **indicio**: un número que en ningún sitio se llama número de contrato o algo parecido, y una versión revisada del mismo documento que fue y vino entre las mismas personas. Lo más débil solo se te propone. Cada relación dice su motivo.

El expediente muestra:

- la **cronología** con compromisos, peticiones, decisiones y retiradas en sus palabras originales. Un clic lleva al pasaje.
- lo **pendiente:** compromisos y peticiones cuyo cumplimiento no consta. Eso no quiere decir que sigan pendientes; quizá se habló por teléfono.
- **contradicciones:** importes, fechas o afirmaciones distintas sobre lo mismo, con los dos pasajes uno al lado del otro.
- **personas, relaciones, números, fechas del texto** y propuestas de lo que podría pertenecer también.
- **notas** para lo que no está en ningún correo.

El **control de tiempo** muestra la situación de entonces: solo lo escrito hasta ese día.

### Corregir

El reconocimiento trabaja con reglas fijas y se equivoca. [[Falsch erkannt]], [[Ist erledigt]], [[Gehört nicht dazu]], [[Zusammenführen]] y [[Gehört zusammen]] lo corrigen. Tus decisiones tienen prioridad y se conservan en cada nueva importación. Están todas en [[Einstellungen]] y se pueden deshacer.

### Informe

[[Bericht]] escribe el expediente como PDF, HTML, Markdown, tabla o datos. Dos opciones:

- [[Namen und Nummern ersetzen]] convierte a las personas en «Persona 2», siempre igual. Calles, lugares, fechas e importes se quedan. Léelo antes de entregarlo.
- [[Mit Passwort]] crea un archivo HTML que se abre en cualquier navegador, pero solo con la contraseña. Sin protección, el archivo queda legible en Descargas.

![Informe](bilder/16-bericht.webp)

## Hallazgos, personas, temas

- **Hallazgos:** posibles relaciones, posibles contradicciones, pendientes con plazo, probablemente la misma persona con dos direcciones. Cada propuesta dice su motivo; decides tú.
- **Personas:** con quién escribes sobre qué, qué está pendiente, qué direcciones van juntas.
- **Temas:** palabras que caracterizan cada conversación. Eso es contar, no entender.

![Hallazgos](bilder/17-entdeckungen.webp)

## Leer un correo

![Contexto](bilder/05-zusammenhang.webp)

- **Conversación**, a la derecha: todos los correos del intercambio. Un punto discontinuo representa un correo que se menciona pero falta.
- **Lo reconocido:** afirmaciones, números, importes y plazos. Un clic los busca en todas partes. Un borde discontinuo significa dudoso.
- La **vista con formato** muestra el correo como lo quiso el remitente, pero no carga nada de internet. Los enlaces no se pueden pulsar, a propósito; su destino real está debajo del correo.

## Adaptar la pantalla

Las distribuciones están arriba a la derecha. Las líneas divisorias se pueden arrastrar y cada distribución recuerda sus anchos. [[Als eigenes Layout speichern]] añade otra con el nombre que quieras. En la vista de tabla eliges tú las columnas. Los colores, el tamaño de letra, el interlineado y el idioma están en [[Einstellungen]].

Teclas: `/` va a la búsqueda, `↑` `↓` o `j` `k` recorren la lista, `Esc` cierra.

## Copias, restaurar, quitar

- **Hacer una copia:** en los ajustes, [[Sicherung anlegen]], mejor en otro disco. Necesita la misma contraseña.
- **Restaurar:** en la página inicial, [[Sicherung prüfen oder wiederherstellen]]. MailTrace compara cada correo con su suma de control y deja todo en una carpeta nueva. La copia no cambia.
- **Quitar correos sueltos:** búscalos y pulsa [[Treffer entfernen]]. Desaparecen de MailTrace, no de Thunderbird, y no vuelven en la próxima importación. Las copias anteriores los siguen conteniendo.
- **Borrar todo:** cierra MailTrace y borra su carpeta de datos; la ruta está en los ajustes.

**Actualizar desde 0.1.0:** abre los mismos datos. MailTrace los convierte la primera vez y calcula los expedientes. Haz antes una copia; 0.1.0 ya no puede abrir los datos convertidos.

## Prueba práctica

[[Praxistest]] contiene 30 preguntas para tus propios correos, por ejemplo «Encuentra un PDF por una palabra que solo está en el documento». MailTrace mide tiempo y clics, tú dices si el resultado era correcto. La salida contiene solo cifras, sin contenido de correos ni palabras buscadas. Solo esta prueba muestra lo bien que funciona el reconocimiento con tus correos.
