# Registro de cambios

🇫🇷 [Français](CHANGELOG.md) · 🇬🇧 [English](CHANGELOG.en.md) · 🇩🇪 [Deutsch](CHANGELOG.de.md) · 🇪🇸 **Español** · 🇷🇺 [Русский](CHANGELOG.ru.md) · 🇸🇦 [العربية](CHANGELOG.ar.md)

## 2.3.0-beta12

- **Zigbee2MQTT, dos instalaciones de Linky TIC**: si ambas leían el ZLinky en el mismo broker MQTT, se desconectaban mutuamente y faltaban medidas. Ahora cada una tiene su propio nombre de conexión.

## 2.3.0-beta11

- **Linky en modo histórico**: la potencia máxima del día se suaviza ahora durante unos 2 minutos, como en el contador. Se acerca así a la de Enedis; antes, un pico breve la inflaba. Los días ya registrados no cambian.

## 2.3.0-beta10

- **Tarifa actual**: escrita completa en la parte superior de la pantalla (« Toutes les heures », « Heures creuses »…) en lugar del código del contador, como «TH..».

## 2.3.0-beta9

- **Potencia instantánea bloqueada**: si deja de cambiar mientras los kWh avanzan, el complemento lo indica y aconseja reconfigurar el ZLinky.

## 2.3.0-beta8

- **Potencia máxima del día**: quedaba vacía cuando el contador dejaba fijo un valor antiguo. Ahora también se estima en ese caso.
- **Importación EDF**: también rellena los huecos de la curva por media hora (ZLinky actualizado o reiniciado), sin tocar las medidas reales ni el total del día.

## 2.3.0-beta7

- **Linky en modo «historique»**: el trifásico se reconoce automáticamente y la potencia máxima del día se estima a partir de la potencia instantánea.
- **ZLinky v18**: con tarifas valle/punta o Tempo, el complemento ya no anima a instalar esta versión e indica el bloqueo comunicado a LiXee.

## 2.3.0-beta6

- **Versión del ZLinky**: tras actualizar el firmware, el complemento podía seguir mostrando la versión anterior. Ahora lee también la entidad de actualización de Home Assistant.
- **Potencia máxima de ayer**: el valor 0 de un ZLinky recién instalado ya no se toma como máximo.

## 2.3.0-beta5

- **Saldo y regularización**: cuando el periodo de facturación no empieza el día 1 del mes, ahora se descuenta el coste de los últimos días. Antes, el saldo era demasiado favorable.
- **Potencia contratada**: un valor enviado en amperios (60 A en monofásico, 20 A en trifásico) se convierte en kVA.

## 2.3.0-beta4

- **Recuadro «Ayer»**: ahora muestra siempre el día anterior, aunque esté incompleto, y lo indica. Antes mostraba el último día completo.
- **Total de un día**: un día incompleto (instalación del ZLinky, avería…) se corrige en « Corriger la base » con el total de Enedis. La corrección se puede retirar.

## 2.3.0-beta3

- **Firmware del ZLinky**: la versión instalada aparece en la parte superior de la página. Una ventana le avisa cuando LiXee publica una nueva versión estable. La actualización se inicia en Zigbee2MQTT o ZHA: Linky TIC nunca modifica su ZLinky.

## 2.3.0-beta2

- **Mudanza**: indique su fecha de llegada en la pestaña **Consommation › Années** («J'habite ici depuis le»). Nada se cuenta, se espera ni se estima antes de ese día. Hasta ahora, el primer mes se estimaba completo.
- **Contador trifásico**: la potencia instantánea leída en Zigbee2MQTT es ahora la de las tres fases, no solo la de la primera. Ya no se da consejo sobre la potencia contratada: el ZLinky solo proporciona el máximo de cada fase. Sus kWh y sus costes ya eran correctos.

## 2.3.0-beta1

- **Historial de MyElectricalData**: recupere sus años anteriores, como totales diarios, en **Réglages › Données et sauvegardes**. Elija una copia de seguridad de su complemento (`.tar`, sin cifrar) o su base (`cache.db`, `myelectricaldata.db`), o pegue un año. Se puede quitar un solo año. Sus días medidos nunca cambian.
- **Ayuda y contacto** (**Réglages**): informar de un problema, proponer una idea o hacer una pregunta.
- **Ningún valor del ZLinky**: si los nombres de las entidades o el topic son incorrectos, la interfaz lo indica («À configurer»).
- **Archivos grandes**: desde el menú de Home Assistant, ya no se rechazan los envíos de más de 16 MB.
- Incluye todas las correcciones de la versión estable 2.2.3.

## 2.2.0-beta32

- **Página Tempo et réseau**: la fecha aparece junto a « Aujourd'hui » y « Demain », y antes de las 6 h el encabezado indica el día siguiente (« Jusqu'à 6 h … → Ven. 25 … »). Un color aún no publicado indica « annoncé vers 10 h 30 ».

## 2.2.0-beta31

- **Página Appareils**: la lista desplegable muestra los aparatos por orden alfabético.

## 2.2.0-beta30

- **Inicio**: los festivos franceses y su víspera se anuncian debajo del saludo (« Veille de Noël », « Joyeux Noël ! »).
- **Encabezado en el móvil**: se mantiene en tres líneas cuando el color del día siguiente aún no se ha anunciado (« à venir »).

## 2.2.0-beta29

- **Encabezado en el móvil**: tres líneas alineadas al ancho de la pantalla en lugar de cuatro.
- **Página Appareils en el móvil**: los nombres ya no se cortan en mitad de una palabra en los períodos anteriores.

## 2.2.0-beta28

- **Gráfico de los aparatos**: las fechas también se muestran a partir de 40 días.

## 2.2.0-beta27

- **Página Appareils reorganizada**: tres pestañas (contrato, año natural, período libre), la lista de aparatos junto al gráfico y la tabla completa desplegable.
- **Gráfico de los aparatos**: por mes en un período largo, luego los días de un mes y después las horas de un día; en kWh o en euros.

## 2.2.0-beta26

- **Página Appareils en el móvil**: las tablas caben en la pantalla, con un color Tempo por línea.

## 2.2.0-beta25

- **Página Appareils, contrato Tempo**: el coste de cada color (azul, blanco, rojo) aparece bajo las horas valle y punta de cada aparato, y una tabla muestra los kWh y el coste de las seis tarifas para el aparato elegido.

## 2.2.0-beta24

- **Página Appareils, copia SQL**: además de descargarla, ahora puedes enviarla a tus destinos (NAS, WebDAV, disco…). Se llama `linky_tic_appareils_…`, y estas copias se cuentan aparte: no sustituyen a tus copias automáticas.

## 2.2.0-beta23

- **Página Appareils, período libre**: un botón **Remettre à zéro** (poner a cero) lo reinicia desde ahora, sin tocar «Mon contrat» ni «Année civile». No se borra nada: puedes seguir eligiendo fechas o deshacerlo.

## 2.2.0-beta22

- **Página Appareils**: una lista desplegable encima de los gráficos permite pasar de un aparato a otro sin volver a la tabla.

## 2.2.0-beta21

- **Página Appareils más sencilla**: ahora solo calcula tu propio contrato. Para cada aparato: kWh y coste en horas valle, en horas punta y el total. La comparación con otras ofertas sigue en **Budget**.

## 2.2.0-beta20

- **Dos contadores por aparato**: la página **Consommation › Appareils** muestra el contador de tu contrato y, debajo, el del año natural. Este va del 1 de enero al 31 de diciembre y se pone a cero solo cada 1 de enero, sin configurar nada; los totales del año terminado se conservan.

## 2.2.0-beta19

- **Contador por aparato**: la página **Consommation › Appareils** puede sumar los kWh y el coste de cada aparato desde la fecha que elijas. El contador se pone a cero con un clic, en una fecha prevista (el 1 de enero, por ejemplo) o cada año en el aniversario de tu contrato. No se borra nada en Home Assistant, y el periodo libre sigue disponible.
- **Periodos anteriores**: en cada puesta a cero, los totales de todos los aparatos se guardan en la base de datos del add-on. Una puesta a cero manual se puede anular. El botón **Sauvegarde SQL** descarga toda la base, con esos totales y el periodo en curso.
- **Horas valle y punta por contrato**: para Tempo y HC/HP, cada aparato indica sus kWh y su coste en horas valle (HC) y punta (HP). La oferta Base, de tarifa única, conserva un solo importe.

## 2.2.0-beta18

- **Total de producción demasiado alto**: si el contador de los paneles pasa un instante por cero (una suma de sensores no disponibles, por ejemplo), Home Assistant puede contar todo su total como producción. El complemento descarta ahora esas horas, imposibles para una vivienda, y lo indica en el registro.

## 2.2.0-beta17

- **Menú Production**: la producción solar sale del menú Logement y tiene su propio menú con cuatro páginas: **Résumé** (resumen, con el reparto entre lo que conserva, exporta y compra), **Années** (años), **Mois** (meses, en kWh o en ahorro) y **Jours** (días). Solo aparece si se registra una producción.
- **Leyenda interactiva**: en el gráfico de producción, haga clic en «Production» o «Export» para ocultar esa serie y ver la otra a su propia escala.
- **Total de producción**: si el contador de los paneles cae y recupera su valor en menos de tres horas, la subida ya no se cuenta como producción.

## 2.2.0-beta16

- **Novedades invisibles tras una actualización**: algunos navegadores o proxys conservaban el script antiguo de la interfaz con la página nueva. La producción solar o la burbuja de versión podían faltar, sin ningún mensaje. Ahora cada versión carga sus propios archivos.

## 2.2.0-beta15

- **Número de contador oculto en los registros**: el PRM se sustituye por un número ficticio, creado al azar en su instalación, que empieza por `00000`. Puede compartir sus registros sin tacharlo. En **Réglages › Compteur**, el botón **Afficher le vrai** muestra su número real si lo necesita. Los sensores y las exportaciones conservan el número real, igual que las líneas de registro anteriores a esta versión.

## 2.2.0-beta14

- **Versión en color**, como en la versión estable 2.1.4: la versión aparece en una burbuja arriba, después de «En ligne», **verde** si el add-on está al día, **naranja** si lleva una versión de retraso, **roja** a partir de dos. La beta cuenta las betas y las versiones estables más recientes.
- **Producción solar ausente tras un arranque**: si la página Production se abría antes de la conexión con Home Assistant, solo mostraba la energía inyectada durante varios minutos. Ahora se actualiza sola.
- **Página Production más clara**: si sus paneles no aparecen, la página dice por qué (conexión en curso, lectura fallida o ningún panel declarado).

## 2.2.0-beta13

- **Autoconsumo solar**, como en la versión estable 2.1.1: la página **Production** muestra lo que producen sus paneles, lo que va a la red y lo que consume en casa, con la tasa de autoconsumo, la parte de sus necesidades y el ahorro en euros.
- **Página Appareils con paneles**: un aparato alimentado por el sol ya no se descarta por superar lo que ha contado el Linky.
- **Versión visible**: el número de versión aparece junto al nombre «Linky TIC», también en la página de inicio de sesión. La beta lleva además la etiqueta **BÊTA**: ya no se pueden confundir cuando están instaladas las dos.

## 2.2.0-beta12

- **Página de aparatos opcional**: ahora está oculta por defecto. Para mostrarla, activa `page_appareils` en la configuración del complemento y reinícialo.

## 2.2.0-beta11

- **Página Appareils: se acabó el «sin consumo» para un aparato que funciona.** Si su contador se queda en 0, sus kWh y su coste se estiman a partir de la potencia medida y se marcan con **≈**. En cuanto el contador avanza, se vuelve a usar su valor real.
- **Aparatos que no han consumido nada**: la página muestra su estado, conectado o no, encendido o apagado, y su potencia actual.

## 2.2.0-beta10

- **Alerta «ZLinky mudo»: se acabaron las falsas alarmas.** Solo se envía tras 15 minutos sin ningún valor del contador: reiniciar Home Assistant o Mosquitto ya no la activa. La hora mostrada es ahora la de París (iba una o dos horas atrasada).

## 2.2.0-beta9

- **Página Appareils: ya no se descarta un consumo real cuando la lectura del Linky llega con retraso.** El aparato se compara ahora también con el consumo de la casa en la hora anterior y en la siguiente.

## 2.2.0-beta8

- **Nueva página Consommation › Appareils**: el consumo y el coste de cada aparato seguido por Home Assistant (termo, enchufes, disyuntores…), día a día y hora a hora, en Tempo, HC/HP y Base. Exportación CSV.
- **Nada que configurar**: la página usa los «Dispositivos individuales» del panel Energía de Home Assistant, con su historial.
- **Saltos falsos descartados**: tras un corte, un enchufe puede enviar todo su total en una hora. Una hora en la que un aparato supera a toda la casa no se cuenta, y la página lo indica.

## 2.2.0-beta7

- **Exportaciones: siempre con el número del contador.** Si el complemento arrancaba con Home Assistant parado, VictoriaMetrics podía recibir todo el historial sin número y luego otra vez con él. Ahora se recuerda el último número leído.
- **Effacer et tout renvoyer** (VictoriaMetrics) quita también los puntos guardados sin número de contador por versiones antiguas. Si ya lo usó con la beta 6, hágalo una vez más.

## 2.2.0-beta6

- **VictoriaMetrics: sumas correctas.** Guardaba una copia de los últimos 3 días en cada envío, lo que inflaba las sumas. Cada punto se envía ahora una sola vez, cuando está terminado; el total de un día llega al día siguiente, hacia la 1 h.
- **Para hacer una vez si usa VictoriaMetrics**: Réglages › Exports › **Effacer et tout renvoyer**, para quitar las copias ya guardadas. El borrado es definitivo: se perderán los puntos más antiguos que el historial del complemento.
- **Color Tempo tras reiniciar Home Assistant**: un mensaje antiguo del contador, sustituido enseguida, podía dar al día un color incorrecto durante unos minutos. Ahora se ignora.

## 2.2.0-beta5

- **Publicación desde el arranque**: los sensores, las estadísticas y la exportación MQTT salen en cuanto termina la recuperación, en lugar de esperar 5 minutos. La exportación MQTT ya no sale como « inconnu » antes de leer el contador.
- **Dos Linky TIC a la vez**: si otro complemento publica el mismo contador por MQTT, por ejemplo la versión estable y la beta, un aviso lo indica.
- **Exportación que no envía nada**: una exportación activada pero mal configurada, o con errores, muestra un punto amarillo en Réglages, con el motivo.

## 2.2.0-beta4

- **Dos menús a elegir**: arriba con pestañas, o a la izquierda con todas las páginas visibles. El botón está a la izquierda del botón del tema, y cada navegador guarda su elección.
- **Páginas reorganizadas**: Accueil, Consommation, Budget, Tempo et réseau, Logement y Réglages. La antigua pestaña État se reparte ahora en Réglages: Compteur, Alertes, Données et sauvegardes, Accès.
- **Páginas más cortas**: las tablas largas y los ajustes poco usados se despliegan, y el comparador muestra primero las 15 ofertas más baratas y la tuya.
- **Teléfono**: las páginas Bilan mensuel y Mon offre ya no se desbordan.

## 2.2.0-beta3

- **Etiqueta energética: agua caliente medida**. Si conoces el consumo real de tu termo, introdúcelo en kWh al año: sustituye la estimación por ocupante. El campo es opcional.

## 2.2.0-beta2

- **Etiqueta energética: estufa de parafina (queroseno)**, como calefacción principal o de apoyo, con la cantidad en litros al año. La página recuerda que un DPE real no tiene en cuenta una estufa portátil y usa la calefacción instalada.

## 2.2.0-beta1

- **Etiqueta energética estimada** (**Mes données › Étiquette énergie**): una nota de A a G según tus últimos 12 meses de consumo, la superficie, la calefacción (eléctrica, bomba de calor, leña, gas, gasóleo…) y el agua caliente. Usa la escala oficial del DPE francés, pero **no es un DPE**.
- **Adónde va tu electricidad**: parte estimada de la calefacción, el agua caliente y el resto, comparada con años anteriores.

## 2.2.4

- **Mudanza**: indique su fecha de llegada en la pestaña **Consommation** («J'habite ici depuis le»). Nada se cuenta, se espera ni se estima antes de ese día. Hasta ahora, el primer mes se estimaba completo.
- **Contador trifásico**: la potencia instantánea leída en Zigbee2MQTT es ahora la de las tres fases, no solo la de la primera. Ya no se da consejo sobre la potencia contratada: el ZLinky solo proporciona el máximo de cada fase. Sus kWh y sus costes ya eran correctos.

## 2.2.3

- **MyElectricalData, quitar un solo año**: en la tarjeta de importación, elija el año que desea quitar, o todos. Es útil cuando el primer año solo tiene unos días. Sus días medidos no cambian.

## 2.2.2

- **MyElectricalData, desde una copia de seguridad**: elija directamente la copia de seguridad de Home Assistant del complemento MyElectricalData (`.tar`, sin cifrar). Linky TIC encuentra solo la base, versión 1 o 2. Era necesario para la versión 2: su archivo está en una carpeta privada que ningún recurso compartido muestra.

## 2.2.1

- **MyElectricalData, todos los años a la vez**: elija el archivo de su base, `cache.db` (versión 1) o `myelectricaldata.db` (versión 2), en **Système › État › Importer l'historique MyElectricalData**. El archivo se lee y luego se borra, y solo se usan los totales por día.
- **Pegar un año** sigue siendo posible. La flecha pequeña de MyElectricalData no copia nada si su página está abierta en `http://`: use entonces el archivo.
- **Archivos grandes**: desde el menú de Home Assistant, se rechazaban los envíos de más de 16 MB (restauración, importaciones). Está corregido.

## 2.2.0

- **Historial de MyElectricalData**: recupere los años guardados por MyElectricalData. Copie allí un año con la flecha pequeña de su tarjeta y péguelo en **Système › État › Importer l'historique MyElectricalData**.
- **Sus mediciones nunca cambian**: solo se rellenan los días sin ninguna medición, y puede retirarlo todo con un clic. Con la opción Base, el coste se calcula con sus precios. Con HC/HP (horas valle/punta) y Tempo, solo se conoce el total del día.
- **Diferencia indicada**: tras la importación, la página compara los días ya medidos con MyElectricalData e indica los kWh de menos o de más.

## 2.1.7

- **Total de producción demasiado alto**: si el contador de los paneles pasa un instante por cero (una suma de sensores no disponibles, por ejemplo), Home Assistant puede contar todo su total como producción. El complemento descarta ahora esas horas, imposibles para una vivienda, y lo indica en el registro.
- **Total de producción**: si el contador de los paneles cae y recupera su valor en menos de tres horas, la subida ya no se cuenta como producción.
- **Leyenda interactiva**: en el gráfico de producción, haga clic en «Production» o «Export» para ocultar esa serie y ver la otra a su propia escala.

## 2.1.6

- **Novedades invisibles tras una actualización**: algunos navegadores o proxys conservaban el script antiguo de la interfaz con la página nueva. La producción solar o la burbuja de versión podían faltar, sin ningún mensaje. Ahora cada versión carga sus propios archivos.

## 2.1.5

- **Número de contador oculto en los registros**: el PRM se sustituye por un número ficticio, creado al azar en su instalación, que empieza por `00000`. Puede compartir sus registros sin tacharlo. En **Système › État**, el botón **Afficher le vrai** muestra su número real si lo necesita. Los sensores y las exportaciones conservan el número real, igual que las líneas de registro anteriores a esta versión.

## 2.1.4

- **Producción solar ausente tras un arranque**: si la página Production se abría antes de la conexión con Home Assistant, solo mostraba la energía inyectada durante varios minutos. Ahora se actualiza sola.
- **Página Production más clara**: si sus paneles no aparecen, la página dice por qué (conexión en curso, lectura fallida o ningún panel declarado).

## 2.1.3

- **Versión en color**: la versión aparece en una burbuja arriba, después de «En ligne», **verde** si el add-on está al día, **naranja** si lleva una versión de retraso, **roja** a partir de dos. El detalle está en **Système › État**. La lista de versiones se lee en GitHub cada 6 horas; sin Internet, la burbuja queda gris.

## 2.1.2

- **Versión visible**: el número de versión aparece junto al nombre «Linky TIC», también en la página de inicio de sesión. La beta lleva además la etiqueta **BÊTA**: ya no se pueden confundir cuando están instaladas las dos.

## 2.1.1

- **Autoconsumo solar**: la página Production muestra ahora lo que producen tus paneles, lo que va a la red y lo que consumes en casa, con la tasa de autoconsumo, la parte de tus necesidades cubierta y el ahorro en euros. Un gráfico muestra cada día la producción por encima de cero y la exportación por debajo.
- **Ajuste**: los paneles del panel de Energía de Home Assistant se usan automáticamente; si no, indica su contador (kWh) en la nueva opción `entite_production`. La exportación sigue siendo la opción `entite_eait`.
- **Sin contrato de venta**, la página ya no pide una tarifa de compra, y los valores pequeños del gráfico se muestran con decimales.

## 2.1.0

- **Contraseña opcional**: en **Système › État › Accès à l'interface**, protege el acceso sin Home Assistant (Docker, Proxmox, puerto 8100). Desactivada por defecto; nunca se pide desde Home Assistant. Con los sensores YAML, vuelve a copiar su texto después de activarla.
- **Próximos días rojos Tempo**: número de días rojos que quedan por sortear hasta fin de mes y días posibles, según las reglas de la CRE para el invierno 2026-2027 (6 rojos a finales de diciembre, de 13 a 19 a finales de enero…).
- **Teléfono**: la pestaña État ya no se desborda.

## 2.0.4

- **Sensores YAML sin tu número de contador**: el texto para copiar ya no contiene el PRM y se puede compartir sin riesgo. Si ya pegaste el texto antiguo, sigue funcionando. Al sustituirlo, los sensores se crean de nuevo: elimina entonces los antiguos.
- **Prefijo explicado**: con un solo contador no hay nada que cambiar.

## 2.0.3

- **Día en curso en directo**: el consumo y el coste del día solo avanzaban por horas completas y no se mostraba nada antes de la 1 h. Ahora siguen cada lectura del contador, en el panel, la tarjeta Linky y MQTT.

## 2.0.2

- **Falsa alerta después de medianoche**: la alerta «Jour Tempo ROUGE demain» (o BLANC) volvía a enviarse hacia medianoche para el día equivocado. El día Tempo cambia a las 6 h y la alerta ya lo tiene en cuenta.
- **Cabecera de medianoche a las 6 h**: «Jusqu'à 6 h» (hasta las 6 h) y «Ensuite» (después) sustituyen a «Aujourd'hui» y «Demain», que inducían a error.

## 2.0.1

- **Importación del historial de Enedis**: se acepta el archivo Excel original aunque el logotipo y la cabecera desplacen la tabla. Ya no hace falta limpiarlo a mano.

## 2.0.0

**Nuevo aspecto, días rojos anunciados antes, sensores sin MQTT.** Incluye las betas 0.9.12. Tus ajustes, tu base y tus sensores no cambian.

- **Nuevo aspecto**, que sustituye al anterior: cinco menús en vez de trece pestañas, legibles en el teléfono; cabecera con los colores Tempo, el estado de la TIC y la carga; panel con indicador de potencia, temporada Tempo y tendencias. El PRM está en la pestaña État.
- **Puntos de alerta**: rojo en Réseau (EcoWatt, día de punta, día rojo, avería de Enedis), amarillo en Système (TIC desconectada, copia fallida).
- **Rojo anunciado**: en cuanto RTE señala un día de punta (PP), a menudo dos días antes, la cabecera lo muestra y se envía una notificación si las has activado.
- **Próximos 14 días Tempo**: color publicado, rojo anunciado o colores aún posibles según las reglas de RTE. El 24 y el 31 de diciembre ya no cuentan como posibles rojos.
- **Sensores sin MQTT** (Système › Exports): unos sesenta sensores escritos directamente en Home Assistant, o una configuración YAML para pegar. No se añade nada por defecto y el modo MQTT no cambia.
- **Corregido: tarjeta Linky bloqueada en un día antiguo.** Sin día rojo, «ayer» se quedaba en el día del último reinicio. Los días que faltan vuelven solos.
- **Color del día**: se lee de RTE si el contador no lo da.

## 0.9.12-beta3

Beta: para probar antes de la versión estable.

- **Tarjeta Linky bloqueada en un día antiguo**: sin día rojo, «ayer» se quedaba en el día del último reinicio de Home Assistant. Ahora un día termina aunque el índice rojo no se mueva. Los días que faltan vuelven solos.
- **Próximo día rojo anunciado**: ya no hay error en el registro de Home Assistant al actualizar.

## 0.9.12-beta2

Beta: para probar antes de la versión estable. **Días rojos anunciados antes, sensores sin MQTT.**

- **Día rojo anunciado**: desde noviembre de 2026, un día PP es un día rojo Tempo. En cuanto RTE lo señala, a menudo dos días antes, aparece un aviso en la cabecera y se envía una notificación. El color oficial prevalece en cuanto se publica.
- **Próximos 14 días** (pestaña Réseau, y 7 días en el panel): color publicado, rojo anunciado o colores aún posibles según el calendario y las cuotas de RTE.
- **Sensores sin MQTT** (pestaña Exports): unos sesenta sensores escritos directamente en Home Assistant, o una configuración YAML para pegar. El modo MQTT no cambia y no se añade nada por defecto.
- **Nuevos sensores**: «Jour PP après-demain» y «Prochain jour rouge annoncé».
- **Fin de temporada**: el 24 y el 31 de diciembre ya no cuentan como posibles días rojos.

## 0.9.12-beta1

Beta: para probar antes de la 0.9.12. **Nuevo aspecto.**

- **Pestañas agrupadas**: cinco entradas en vez de trece (Tableau de bord, Mes données, Contrat, Réseau, Système), con menús desplegables. Todo cabe en un teléfono.
- **Cabecera**: color Tempo de hoy y de mañana, estado de la TIC, tarifa actual y carga respecto a la potencia contratada. Un solo botón para el tema. El PRM está en la pestaña État.
- **Puntos de alerta**: rojo en Réseau (EcoWatt, día de punta, mañana rojo, avería de Enedis), amarillo en Système (TIC desconectada, copia fallida).
- **Panel**: saludo, indicador de potencia, temporada Tempo, tendencias, horas valle rayadas y línea de media en el gráfico.
- **Rama beta**: las betas ya no se ofrecen a todos. Esta versión se instala junto a la estable; `publier_capteur` y `publier_statistiques` están desactivados por defecto.

## 0.9.11

**Base guardada en varios NAS, Eco-Devices leído en directo, día en curso en la tarjeta.** Incluye las betas 1 a 5.

- **Copia directa por CIFS/SMB y NFS** (pestaña État): indica la dirección de la carpeta, `\\192.168.1.22\Partage\linky_tic` o `192.168.1.22:/volume1/Partage/linky_tic`. No hay que montar nada en Home Assistant ni en el host Proxmox.
- **Varios destinos**: hasta 20 (Synology, OpenMediaVault, Windows, WebDAV, disco USB…), cada uno con su frecuencia y su número de copias, servidos a la vez. Si uno falla, los demás se sirven igualmente y se reintenta una hora después. Se conserva el envío WebDAV ya configurado.
- **Mensajes precisos**: contraseña rechazada, recurso no encontrado, permisos insuficientes, disco lleno, copia que se quedó en el disco local…
- **Eco-Devices**: puede sustituir al ZLinky. La tarifa actual, los colores de hoy y de mañana, la opción tarifaria y la potencia contratada se leen en su entidad de potencia (opción `entite_sinsts`). Consulta la documentación.
- **PRM introducido a mano** (opción `prm`, facultativa), para las fuentes que no lo dan.
- **Día en curso sin MQTT**: nuevo sensor `sensor.tic_linky_<PRM>_today` (kWh desde medianoche, coste, HC/HP, color), actualizado cada 5 minutos y leído por la tarjeta `content-card-linky-new` 0.19.0.
- **Menú todavía invisible para un perfil no administrador** tras la actualización: desactiva y vuelve a activar «Mostrar en la barra lateral» en la página del complemento, o reinicia Home Assistant.

## 0.9.11-beta5

Beta: para probar antes de la 0.9.11.

- **Día en curso sin MQTT**: nuevo sensor `sensor.tic_linky_<PRM>_today`, con el consumo desde medianoche, su coste, el detalle HC/HP y el color, actualizado cada 5 minutos. La tarjeta `content-card-linky-new` 0.19.0 lo encuentra sola.

## 0.9.11-beta4

Beta: para probar antes de la 0.9.11.

- **PRM introducido a mano** (opción `prm`, facultativa): para las fuentes que no dan el número del punto de suministro, como un Eco-Devices. El sensor de la tarjeta Linky y la exportación MQTT usan entonces ese número. Fuera de Home Assistant OS, el campo está en la pestaña Configuración.
- **Eco-Devices**: la tarifa actual (HP o HC), los colores de hoy y de mañana, la opción tarifaria y la potencia contratada se leen en la entidad de potencia («Téléinfo 1», opción `entite_sinsts`). La documentación explica cómo leer sus sensores en lugar del ZLinky.

## 0.9.11-beta3

Beta: para probar antes de la 0.9.11.

- **Conexión directa por CIFS/SMB y NFS**: indica la dirección de la carpeta, por ejemplo `\\192.168.1.22\Recurso\linky_tic` (como en el Explorador de Windows) con usuario y contraseña, o `192.168.1.22:/volume1/Recurso/linky_tic` en NFS. Ya no hay que montar nada en Home Assistant ni en el host Proxmox, y las carpetas que faltan se crean.
- **Mensajes precisos**: servidor apagado, contraseña rechazada, recurso no encontrado, permisos insuficientes o disco lleno. Una dirección `http://` indicada para un recurso se rechaza con una explicación.

## 0.9.11-beta2

Beta: para probar antes de la 0.9.11.

- **Copia en el disco local**: si la carpeta elegida no está en un recurso de red ni en otro disco, el destino muestra «⚠️ disque local» (disco local) y explica cómo añadir el recurso, en lugar de «à jour» (al día). La prueba, el envío conjunto y el registro también lo indican.

## 0.9.11-beta1

Beta: para probar antes de la 0.9.11. **Base guardada en varios NAS, PC y proveedores a la vez.**

- **Varios destinos** (pestaña Estado, tarjeta «Sauvegarder la base»): hasta 20, cada uno con su nombre, su frecuencia y su número de copias. La base se exporta una vez y se envía a todos al mismo tiempo; si uno falla, los demás se sirven igualmente y se reintenta una hora después. Botón **Tout sauvegarder maintenant** (guardar todo ahora). El envío WebDAV ya configurado se conserva.
- **Recurso de red o disco**: nuevo tipo de destino, para un recurso CIFS/SMB o NFS (Synology, OpenMediaVault, Windows…) o un disco USB.
- **Montaje por Home Assistant**: añade el recurso en *Ajustes › Sistema › Almacenamiento*, con el uso «Compartir». Aparece en `/share/<nombre>`, y la interfaz propone los recursos ya montados. Para ello, el add-on recibe acceso de escritura a `/share`.
- **NAS desconectado**: no se copia nada en el disco de Home Assistant en lugar del recurso; el fallo se anota en el registro y se reintenta una hora después.
- **WebDAV**: un error 405 indica ahora que la dirección o el puerto no es un servidor WebDAV.

## 0.9.10

**Menú visible para todos los perfiles, en solo lectura para los no administradores.**

- **Barra lateral**: la entrada «Linky TIC» solo aparecía para los administradores de Home Assistant. Ahora la ven todos los usuarios. Para ocultarla en un perfil, edita la barra lateral de ese perfil.
- **Solo lectura**: un usuario no administrador consulta el consumo, los costes, la curva, el contrato, la comparación y la red. Las pestañas Exportaciones y Estado y todos los formularios quedan ocultos, y el add-on también rechaza sus cambios. Una etiqueta «Lecture seule» (solo lectura) lo indica.
- **Sin cambios**: acceso completo para los administradores, por el puerto directo 8100 (sin contraseña, desactivado por defecto) y fuera de Home Assistant OS.

## 0.9.9

Correcciones de la interfaz.

- **«—» en lugar de «-1,0»**: en una instalación nueva, la casilla «HC / HP ayer» del panel mostraba «-1,0 / -1,0 kWh» mientras no se había registrado ningún día. Ahora muestra «—», como las demás casillas sin datos.
- **Configuration en la primera apertura** (fuera de Home Assistant OS, por ejemplo en un contenedor Proxmox): mientras Linky TIC no esté configurado, la interfaz se abre en la pestaña Configuration y ya no en el panel.

## 0.9.8

Igual que la 0.9.8-beta1, probada en una instalación real (periodo de facturación desde el 13/10).

- **Periodo de facturación desde el día exacto** (pestaña Por mes): un periodo que empieza el 13/10 ya no cuenta del 1 al 12 de octubre, que pertenecen a la factura anterior. El primer mes solo cuenta sus días dentro del periodo, y los últimos días (del 1 al 12/10 del año siguiente) forman una última fila, sin cuota. El consumo y el coste mostrados coinciden ahora con el detalle de la factura.
- **Regularización estimada según la estación**: cada mes por venir se estima con el coste del mismo mes del año anterior, si se conoce completo, en lugar de la media de los meses pasados (que sobrestimaba el verano tras un inicio de periodo en invierno). Sin historial se usa el coste medio por día de los meses conocidos. La estimación de cada mes por venir aparece en la tabla, y la entidad MQTT «Régularisation estimée» sigue el mismo cálculo.

## 0.9.8-beta1

Beta: para probar antes de la 0.9.8.

- **Periodo de facturación desde el día exacto** (pestaña Por mes): un periodo que empieza el 13/10 ya no cuenta del 1 al 12 de octubre, que pertenecen a la factura anterior. El primer mes solo cuenta sus días dentro del periodo, y los últimos días (del 1 al 12/10 del año siguiente) forman una última fila, sin cuota. El consumo y el coste mostrados coinciden ahora con el detalle de la factura.
- **Regularización estimada según la estación**: cada mes por venir se estima con el coste del mismo mes del año anterior, si se conoce completo, en lugar de la media de los meses pasados (que sobrestimaba el verano tras un inicio de periodo en invierno). Sin historial se usa el coste medio por día de los meses conocidos. La estimación de cada mes por venir aparece en la tabla, y la entidad MQTT «Régularisation estimée» sigue el mismo cálculo.

## 0.9.7

- **Por mes**:
  - «Cuotas cobradas» ya no cuenta los meses sin cobro (0 €);
  - «Coste real» pasa a ser «Coste del periodo», que indica que el mes en curso se extrapola al mes completo;
  - «Regularización estimada» solo aparece si quedan meses por venir en el periodo (si no, repetía el saldo);
  - ya no hay línea de cuota a 0 € en el gráfico;
  - estado «Normal» en gris, para no confundirlo con «Ahorro» (verde);
  - una suscripción no introducida con la cuota se muestra «—» (cuenta la de la oferta).
- Barra de pestañas más compacta en pantallas medianas: cabe en una línea con unos 1000 px de ancho.

## 0.9.6

- **Instalación y actualizaciones más rápidas**: Home Assistant descarga la imagen ya lista desde ghcr.io (amd64 y aarch64) en lugar de construirla en tu equipo. Las versiones de las dependencias están fijadas: la imagen es la que se probó.
- **Perfil AppArmor**: el complemento solo puede escribir en sus propios datos (`/data`) y carpetas temporales, y solo ejecuta los programas de su imagen. Mejor nota de seguridad en Home Assistant.
- La supervisión del complemento usa el `HEALTHCHECK` de la imagen (la misma comprobación `/api/sante` de la interfaz y de la base) en lugar de la antigua opción `watchdog`: el Supervisor sigue reiniciando el complemento si deja de responder.
- Opciones del complemento traducidas al inglés en Home Assistant.

## 0.9.5

- **Corrección**: las opciones `grafana_password`, `admin_password` y `mode_demo` se ignoraban, porque faltaba en la imagen `jq`, que las lee al arrancar. El acceso PostgreSQL para Grafana (`grafana_ro`), el acceso completo (`linky_admin`) y el modo demo vuelven a funcionar. El registro muestra «Accès Grafana activé» cuando la contraseña se tiene en cuenta.
- La construcción comprueba ahora que `jq` está presente en la imagen.

## 0.9.4

- Textos, documentación y catálogo incluido reescritos; catálogo de ofertas actualizado (tablas Enercoop «FlexiWatt Nuit & Week-end» como `HC_NUIT_WEEKEND`). Ningún cambio de funcionamiento.
- El sensor de la tarjeta content-card-linky-new lo sirve la ruta `api/capteur` de la interfaz.

## 0.9.3

- **Corregir la base**: el registro de inyección **EAIT** (producción) se corrige como los demás registros (señalado en el foro HACF); la producción se recalcula al momento. Útil para quitar lecturas antiguas en Wh, guardadas antes de la conversión automática de la 0.9.2.
- Los registros de la lista se nombran según la opción del contador: «EASF01 Base», «EASF01 HC» / «EASF02 HP», o los seis registros Tempo.

## 0.9.2

- **Unidades de las entidades convertidas automáticamente** (señalado en el foro HACF): un ZLinky que publica sus registros en **Wh** (o MWh), o sus potencias en **kVA** / **kW**, ya no necesita pasarse a kWh y VA. Se lee la unidad de cada entidad (estado inicial y cada nuevo estado) y se convierte el valor; el historial leído en Home Assistant toma la unidad actual de la entidad, y sus estadísticas se piden directamente en kWh. Antes, los registros en Wh se tomaban por kWh (valores 1.000 veces demasiado grandes) y un cambio de unidad creaba un salto enorme en un solo día.

## 0.9.1

- **Color Tempo de los días**: el reloj del contador va unos segundos por delante del de Home Assistant; el valor STGE del nuevo día Tempo, fechado a las 5:59, se guardaba en la víspera y sustituía su color (un domingo mostrado «Rojo», por ejemplo). Corregido:
  - un valor leído entre las 5:50 y las 6:10 ya no fija el color;
  - cada día toma el color **más veces leído** en el contador (color del día, si no el anunciado la víspera, si no LTARF): un valor antiguo republicado por Home Assistant (de noche, al volver el ZLinky) ya no se impone. Esta votación se rehace en cada ciclo sobre los últimos días.
  - En el primer arranque, los colores leídos en el contador se **recalculan una vez sobre todo el historial**, y después se recalculan los días. Las correcciones manuales siguen teniendo prioridad. Los costes no se veían afectados (vienen de los registros).

## 0.9.0

- **Importación del historial de Enedis** (petición en el foro HACF): para quienes no son clientes de EDF, los datos diarios descargados del sitio de Enedis (`.xlsx` leído directamente, u hoja guardada en CSV) se importan desde **État › Importer l'historique Enedis**.
  - Valores en kWh o Wh, consumos o registros acumulados, fechas de Excel: todo se reconoce; un fichero anunciado como «index» pero que contiene consumos diarios se lee como tal.
  - El consumo se importa en la opción base; la producción inyectada, en todas las opciones. El registro se reconstruye hacia atrás desde la primera lectura del ZLinky (o de la importación de EDF), que nunca se sustituye.
- **Producción solar y compra EDF OA** (petición en el foro HACF): nueva pestaña **☀️ Production**, visible en cuanto el contador publica el registro de inyección (EAIT).
  - Producción por día, por mes y por año de contrato, gráfico de los últimos 30 días.
  - **Contrato de compra**: fecha de puesta en servicio y tarifas fechadas (revisadas cada año); ingresos de cada día a la tarifa vigente.
  - Exportación MQTT y descubrimiento: producción de hoy, de ayer, del mes y del año de contrato, ingresos del mes y del año, **tarifa de compra** (precio de venta para el panel de Energía).
  - Cálculo a partir de los máximos horarios del registro, hechos por PostgreSQL: rápido incluso con miles de lecturas al día.
- Demo local: `LINKY_TIC_DEMO_SOLAIRE=1` añade paneles solares ficticios y un contrato de compra.

## 0.8.2

- **Panel principal**: dos mosaicos para el día en curso, **Aujourd'hui** (kWh desde medianoche, coste, hora del cálculo) y **HC / HP aujourd'hui** (color del día y tarifa en curso; oculto en opción base).
- **En directo**: al abrir el panel principal, se recalcula el día en curso (como mucho una vez por minuto, además del ciclo de 5 minutos), y los mosaicos y el gráfico se actualizan cada minuto mientras se muestra.
- Mosaicos más compactos: los nueve caben en una línea en una pantalla ancha, y el valor ya no salta de línea.

## 0.8.1

- **Potencia máxima**: la barra de un pico registrado antes de las 6 h toma el color Tempo de la víspera (el día Tempo va de 6 h a 6 h), y no el del día que empieza a las 6 h (señalado en el foro HACF). La información emergente indica el color del día en el momento del pico.

## 0.8.0

- **Opciones base y horas valle (HC/HP)**: Linky TIC ya no está reservado a los contadores en opción Tempo (petición en el foro HACF).
  - La opción se **lee en el contador** (NGTF: `BASE`, `H PLEINE/CREUSE`, `TEMPO`), o se fuerza con la nueva opción `option_tarifaire` (también en la pestaña Configuration fuera de Home Assistant OS). Un cambio de opción relanza el cálculo del historial.
  - Registros leídos según la opción: EASF01 en base; EASF01 (HC) y EASF02 (HP) en horas valle; los seis en Tempo.
  - Fuera de Tempo, sin color de día: las pantallas muestran **Base**, o **HC** y **HP**, sin columnas ni leyendas Azul / Blanco / Rojo; las pastillas de color de la cabecera se ocultan.
  - **Contrato**: las ofertas **Base** o **HC/HP** del catálogo se aplican según la opción (historial de tablas incluido); la introducción manual pide un precio (base) o dos (HC y HP).
  - **Comparativa**: la tabla introducida a mano se valora en la opción del contador.
  - **Estadísticas de Energía**: `linky_tic:conso_base` / `cout_base`, o `conso_hc`, `conso_hp`… fuera de Tempo.
  - **Exportación MQTT y descubrimiento**: entidades **Index Base**, **Index HC** / **Index HP**, **Prix Base** o **Prix HC** / **Prix HP**; los precios Blanco y Rojo y el color de ayer ya no se publican fuera de Tempo.
  - Importación de los ficheros de EDF fuera de Tempo: se toma la curva (horas valle de 22 h a 6 h).
- Demo local: `LINKY_TIC_DEMO_OPTION=BASE` o `HC` para un contador ficticio en otra opción.
- Interfaz: la pestaña abierta por un enlace directo espera el estado de Linky TIC (opción del contador) antes de mostrarse.

## 0.7.1

- **Precios Tempo en la exportación MQTT** (petición en el foro HACF): nuevo topic `prix` con la tabla vigente, `BLEU`, `BLANC` y `ROUGE` × `HC` y `HP` en €/kWh con IVA, y el término fijo mensual. Estos valores siguen la oferta elegida en **Contrat**, que el catálogo de ofertas mantiene al día (o tus precios introducidos).
  - Descubrimiento de Home Assistant: 6 entidades **Prix bleu HC** … **Prix rouge HP** (EUR/kWh) y **Abonnement mensuel**; la primera lleva toda la tabla en atributos.
  - Visor de mensajes MQTT: categoría «Prix».

## 0.7.0

- **Pestaña Configuration fuera de Home Assistant OS** (contenedor LXC [linky-tic-proxmox](https://github.com/Marlboro62/linky-tic-proxmox)…): la fuente del ZLinky (Zigbee2MQTT: bróker, puerto, topic, credenciales, TLS; o entidades de Home Assistant) y Home Assistant (dirección y token de larga duración, opcionales con Zigbee2MQTT) se ajustan en la interfaz.
  - En la primera apertura, la pestaña se abre automáticamente: mientras no haya nada ajustado, Linky TIC espera sin conectarse.
  - Botones **Tester le broker** (espera un mensaje del ZLinky en el topic) y **Tester Home Assistant**.
  - **Enregistrer et redémarrer** escribe los ajustes en el fichero de opciones y reinicia Linky TIC (systemd); los secretos nunca se devuelven a la interfaz.
- Fuera de Home Assistant OS, la casilla «Broker de Home Assistant» de la exportación MQTT está desactivada (sin Supervisor).
- En el complemento no cambia nada: los ajustes siguen en la pestaña Configuración de Home Assistant, y la pestaña de la interfaz no aparece.

## 0.6.0

- **Fuente Zigbee2MQTT** (opción `source: mqtt`): el ZLinky se lee **directamente en el topic de Zigbee2MQTT** (`zigbee2mqtt/Lixee` por defecto, bróker y credenciales en opciones), sin pasar por Home Assistant. Útil cuando Zigbee2MQTT funciona en otro servidor, y para la instalación en contenedor LXC ([linky-tic-proxmox](https://github.com/Marlboro62/linky-tic-proxmox)).
  - Claves del convertidor LiXee utilizadas: registros `current_tier1…6_summ_delivered` (EASF01 a 06), `current_summ_delivered` (EAST), `current_price` (LTARF), `current_tarif` (NGTF), `status_register` (STGE), `apparent_power` (SINSTS), `active_power` (CCASN), `active_power_max` y `drawn_v_a_max_n1` (SMAXSN), `available_power` (PREF), `site_id` (PRM).
  - Solo se guardan los valores que cambian (Zigbee2MQTT republica todo el mensaje).
  - Home Assistant pasa a ser **opcional**: sin token, las entidades llegan por la exportación MQTT con descubrimiento; con Home Assistant, el sensor, las estadísticas de Energía y las notificaciones siguen disponibles.
  - Pestaña Estado: fuente utilizada y estado del bróker. Reconexión automática al bróker.
- La fuente por defecto sigue siendo `ha`: no cambia nada en una instalación existente.

## 0.5.1

- **Modo demo**: la TIC ya no se muestra «fuera de línea» al cabo de 15 minutos. El ZLinky ficticio no envía nada de forma continua; ahora se considera siempre en línea (pestaña Estado, entidad MQTT «TIC en ligne», alerta «ZLinky muet»).
- **Demo en línea** en GitHub Pages: https://marlboro62.github.io/linky-tic-addon/demo/ (instantánea congelada, acciones desactivadas).

## 0.5.0

Primera versión estable y pública. Recoge todo el trabajo de las betas 0.4.0-beta1 a beta33 (detalle abajo):
- consumo diario, valle/punta por color Tempo, costes con tablas fechadas, potencia máxima y curva de 30 min, **solo a partir de la TIC** del ZLinky, con el historial anterior al ZLinky (archivo de EDF);
- cuotas, saldo y regularización estimada, desglose de la factura, **comparativa de todas las ofertas** del catálogo colectivo;
- **pestaña Red**: Tempo y fin de temporada, EJP, días PP, EcoWatt, intensidad de carbono, servicios de Enedis, sin cuenta;
- **notificaciones** de Home Assistant, **análisis de la potencia contratada**, **exportación MQTT** con descubrimiento de Home Assistant (unas sesenta entidades, entre ellas el precio actual del kWh), InfluxDB y VictoriaMetrics, panel de **Grafana**;
- copia de Home Assistant **en caliente**, watchdog, exportación y restauración de la base, envío WebDAV, **modo demo**.

Otros cambios de esta versión:
- **Modo demo**: la tarjeta Tempo de la pestaña Red se calcula sobre el calendario ficticio.
- **Corregido**: abrir o recargar la página directamente en la pestaña Comparativa mostraba «Cannot access 'CP' before initialization»; la pestaña inicial se abre ahora cuando todo el script está cargado.
- **Corregido**: al abrir en una pestaña (enlace `#etat`…), el navegador desplazaba la página hasta la sección del mismo nombre. Los enlaces de pestañas tienen ahora la forma `#/etat`; los antiguos se siguen reconociendo.
- Repositorio público: instalación sin token, botón «Añadir el repositorio», capturas de la demo en el README, licencia MIT.

## 0.4.0-beta33

- **Fin de la temporada Tempo** (pestaña Red, tarjeta Tempo): días rojos restantes frente a los días laborables en que aún pueden caer (de lunes a viernes, sin festivos, hasta el 31 de marzo), es decir la proporción de los próximos días laborables que serán rojos y el número medio por semana; mismo cálculo para los blancos (sin domingos, hasta el 31 de agosto). Entidad MQTT «Jours ouvrés à venir en rouge» (%).
- **Tamaño de la base** (pestaña Estado): tamaño total, tablas más grandes y lecturas añadidas en 30 días. Las lecturas brutas no se reducen: sirven para recalcular todo el historial cuando cambia una tabla de precios, y solo ocupan unas decenas de MB.

## 0.4.0-beta32

- **Precio actual del kWh** (MQTT, €/kWh con IVA): precio del color y la hora en curso según tu tabla. Para elegir en el panel de Energía como «entidad con el precio actual», y valorar también el consumo de cada aparato seguido.
- **Descubrimiento MQTT reenviado solo si cambia** (o si cambia el bróker), y al menos una vez por hora; siempre reenviado con «Publier maintenant». Menos tráfico, sobre todo a través de un puente Mosquitto.
- **Cálculo compartido**: la exportación MQTT y las notificaciones usan el mismo contenido, calculado una vez por ciclo de 5 minutos.
- **Alerta de cuota**: solo a partir de 7 días de datos en el mes (a principio de mes, un solo día rojo inflaba la estimación).

## 0.4.0-beta31

- **Pestaña Red reorganizada**: banner de resumen «Hoy / Mañana» arriba (Tempo, EJP, día PP, EcoWatt, carbono); cuadrícula ordenada: Tempo, EJP y EcoWatt, después los días PP a doble ancho (reglas a la derecha) junto a la intensidad de carbono, y después el estado de los servicios de Enedis a todo lo ancho. Sin grandes huecos entre tarjetas; 2 columnas y luego 1 en pantallas más estrechas.
- **EcoWatt**: días en orden cronológico, a partir de hoy.

## 0.4.0-beta30

- **Días EJP** (MQTT): «Oui» / «Non» en lugar de «Activé» / «Désactivé» (sensores en lugar de sensores binarios; los antiguos se retiran automáticamente de Home Assistant). Valor desconocido mientras no se lea el calendario de EDF.
- **Estado de la cuota** (MQTT): «Économie», «Normal» o «Dépassement» en lugar del valor bruto.

## 0.4.0-beta29

- **Notificaciones de Home Assistant** (pestaña Estado): día Tempo rojo (o blanco) mañana, día PP o EJP mañana, EcoWatt naranja o rojo, cuota superada, potencia cercana al límite (máximo del día, umbral ajustable), ZLinky silencioso. Cada alerta se envía una sola vez; servicio a elegir: notificación persistente o `notify.*` (aplicación móvil). Botón «Envoyer un test».
- **Potencia contratada** (pestaña Potencia): máximo anual, percentil 95, días por encima del 90 % y del 100 %, consejo (mantener, bajar, subir un escalón) y diferencia anual de término fijo según el catálogo de tu oferta.
- **MQTT**: tasa de carga, saldo de cuotas y regularización estimada (según el inicio de periodo de la pestaña Consumo, ahora también guardado por el complemento), consejo y días cercanos a la potencia contratada, potencia máxima anual. En Tempo, registros llamados «Index HC Bleu»… y activados; registro de inyección (EAIT) publicado si existe.
- **Comparativa**: horas valle del distribuidor **leídas en el contador** (registro del distribuidor del STGE, últimos 30 días), usadas por defecto y propuestas junto a la introducción manual.
- **Grafana**: panel listo para importar (`grafana/linky-tic.json`), consultas comprobadas en las pruebas sobre el esquema real.
- **Pestaña Estado**: tasa de carga, registro de inyección (EAIT) si existe, y bits «pointe mobile» del STGE explicados: en Tempo, el contador indica ahí el color del día (PM0 azul, PM1 blanco, PM2 rojo) y, como preaviso, el del día siguiente.

## 0.4.0-beta28

- **Copia de Home Assistant en caliente**: el complemento ya no se detiene durante las copias. Justo antes, la base se copia con `pg_dump` en `/data/sauvegarde_ha` (copia coherente), y los ficheros de PostgreSQL se excluyen de la copia. Tras una restauración, la base se recrea desde esa copia al arrancar. Una copia que quede en un sistema en marcha simplemente se borra, sin tocar la base.
- **Watchdog**: ruta `/api/sante` (interfaz y base); el Supervisor reinicia el complemento si deja de responder.
- **TIC en línea**: el complemento sigue el último valor recibido del ZLinky. Fuera de línea si no llega nada en 15 minutos o si el ZLinky no está disponible en Home Assistant: pestaña Estado, y entidades MQTT «TIC en ligne» y «Dernière valeur du ZLinky» (diagnóstico).
- **CI**: sintaxis de la interfaz (JavaScript) y de los scripts shell comprobada, y prueba completa de la copia en caliente en la imagen (copia, restauración, copia olvidada).

## 0.4.0-beta27

- **EcoWatt sin cuenta: previsión de D a D+3** leída como lo hace el sitio monecowatt.fr de RTE (fichero público de la señal), en lugar de solo los días pasados de ODRÉ, que terminan la víspera.
  - Misma lectura que el sitio: nivel del día y franjas hora a hora; un fichero antiguo se desplaza, y los días sin señal publicada son «sin alerta» (mostrados «par défaut» en la pestaña Red).
  - Los días pasados siguen siendo los de ODRÉ; sin monecowatt.fr, se vuelve a ODRÉ solo. La clave de la API de RTE tiene prioridad si se introduce.
  - Entidades «EcoWatt aujourd'hui» y «EcoWatt demain»: producción descarbonizada, sin alerta, sistema eléctrico tenso o muy tenso.

## 0.4.0-beta26

- **Descubrimiento MQTT de Home Assistant** (tarjeta MQTT, marcada por defecto): Home Assistant crea el dispositivo «Linky TIC» y unas cincuenta entidades a partir de los mensajes de la exportación: potencia, colores Tempo, registros, consumo y coste (día, víspera, semana, mes, año), factura estimada del mes y diferencia con la cuota, días Tempo, EJP y PP restantes, EcoWatt, intensidad de carbono, API de Enedis, puesto de la oferta y ahorro posible, versión y última publicación.
  - Configuraciones bajo `homeassistant/<componente>/linky_tic_<PRM>/<entidad>/config` (prefijo ajustable), siempre retenidas; desmarcar la casilla las borra.
  - Disponibilidad seguida por el topic `etat`. Los registros EASF01 a EASF06 están desactivados por defecto.
  - Nuevos campos en los mensajes: `aujourdhui` y `demain` para los días PP y EcoWatt, `economie` en la comparativa.
  - Con un bróker externo, la tarjeta muestra las líneas que hay que añadir al `bridge.conf` de un puente Mosquitto.

## 0.4.0-beta25

- **Estadísticas de Energía**: para las estadísticas de coste (€), el metadato `unit_class` se envía ahora explícitamente, con el valor `null`. Se omitía, lo que provocaba en Home Assistant el aviso «recorder/import_statistics called without specifying unit_class in metadata» en cada importación (más de 1.200 veces); estas importaciones se habrían rechazado a partir de HA 2026.11.

## 0.4.0-beta24

- **Exportación MQTT** (pestaña Exports): todos los datos se publican en JSON, como mensajes retenidos, bajo `linky_tic/<PRM>/`.
  - **Contenido**: estado, valores instantáneos, consumo (hoy, ayer, semana, mes, año, últimos 7 días), balance mensual, señales de la red (Tempo, EJP, días PP, EcoWatt, carbono, Enedis) y comparativa de ofertas.
  - **Bróker**: el de Home Assistant (Mosquitto) por defecto, con las credenciales que proporciona el Supervisor (`services: mqtt:want`), o cualquier bróker (host, puerto, credenciales, TLS).
  - **Ajustes**: prefijo, QoS, retain y frecuencia.
  - **Botones** Probar la conexión y Publicar ahora. La tarjeta **Messages MQTT** relee el bróker y muestra los mensajes por categoría.
  - El último mensaje sale con QoS 1 y acuse de recibo: no se pierde ningún mensaje QoS 0 al desconectar.
- Casillas de los formularios alineadas con su texto (MQTT, WebDAV).
- La demo en PC funciona en Windows con la exportación MQTT (bucle «selector»); los comandos `pg_dump` y `psql` se ejecutan en un hilo aparte.

## 0.4.0-beta23

- **Días PP (periodos punta)** en la pestaña Red: señales PP del mecanismo de capacidad, leídas en la API pública de RTE (services-rte.fr, sin cuenta).
  - **Hoy, mañana y pasado mañana**: día PP, no PP, pendiente de publicación, o fuera de periodo.
  - **Banner «próximo anuncio»**: un día PP se anuncia en D-2 a mediodía o en D-1 a las 9:30, un día no PP la víspera a las 19 h.
  - **Contadores**: días señalados sobre 22 y restantes, 6 de ellos antes del 31 de diciembre.
  - **Fechas de la temporada** (1 de noviembre → 31 de marzo) y fecha de la última publicación de RTE.
  - **Reglas en claro**: solo días laborables; nunca fines de semana, festivos, 24 y 31 de diciembre; anuncio desde D-3 si EcoWatt está naranja o rojo; un día PP nunca se anula.

## 0.4.0-beta22

- **Pestaña Red**: cinco tarjetas, leídas directamente en las fuentes públicas, sin cuenta ni integración de Home Assistant.
  - **Tempo** (RTE): hoy, mañana, días usados y restantes de la temporada.
  - **EJP** (EDF): hoy, mañana, días activados y restantes, últimos días EJP.
  - **EcoWatt** (RTE): señal hora a hora. Los días pasados vienen de los datos abiertos; la previsión de los 4 próximos días requiere una clave opcional de RTE (opción `rte_ecowatt_cle`).
  - **Intensidad de carbono** (RTE éCO2mix): gCO₂eq/kWh, parte fósil, mínimo y máximo en 24 h, curva horaria, CO₂ del hogar en el día.
  - **Estado de los servicios de Enedis** (DataHub): las API Data Connect de producción.
- **Comparativa**: las ofertas EJP se valoran sobre los **días EJP reales** del calendario de EDF, y ya no se marcan con ≈.
- Opciones `signaux` y `rte_ecowatt_cle`.

## 0.4.0-beta21

- **Interfaz más ancha**: la página usa hasta 1.920 px de ancho (frente a 1.280 px), como la barra de navegación. La tabla de la comparativa cabe entera en una pantalla ancha, y los nombres largos de ofertas pasan a la línea siguiente.
- **Comparativa**: en el mosaico «La moins chère», la diferencia va en su propia línea («… en el periodo, es decir … al mes»). El doble «· ·» ha desaparecido.

## 0.4.0-beta20

- **Consumo por año y por periodo de contrato, juntos**: las tarjetas por año natural (1 de enero → 31 de diciembre) siguen mostrándose, y una segunda serie de tarjetas sigue la **fecha del contrato** («Début du contrat», por ejemplo 13/10). Cada periodo vuelve a empezar en esa fecha, como las facturas y el calendario de pagos. Ambas series se comparan con el mismo periodo del año anterior, en kWh o €. Los análisis de la página (reparto, comparaciones mensuales) y la página Mensual siguen el periodo de contrato.

## 0.4.0-beta19

- **Comparativa de ofertas** (nueva pestaña): tu consumo real del periodo (últimos 12 meses por defecto), media hora a media hora, valorado al precio actual de cada oferta del catálogo para tu potencia, término fijo incluido.
  - **Clasificación** de la más barata a la más cara. **Tu oferta** (catálogo o tabla introducida) aparece resaltada en su puesto.
  - **Diferencia** con tu oferta en el periodo y **por cuota**. El panel principal da también la cuota estimada con la oferta más barata.
  - **Todos los tipos de oferta** se valoran: Base, HC/HP, Tempo, EJP, Base Week-end, HC Week-end, HC Nuit & Week-end, Estacional, Flex.
  - **Filtro por tipo** de oferta.
  - **Horas valle** de las ofertas HC/HP ajustables (franjas de tu punto de suministro).
  - **Aproximaciones** marcadas con ≈: días EJP, Flex y de punta tomados iguales a los días rojos Tempo.

## 0.4.0-beta18

- **Modo demo**: un año de datos ficticios y creíbles (calendario Tempo de cada temporada, hogar de 9 kVA con calefacción eléctrica, oferta EDF Tempo, cuotas), procesados por el mismo motor que la importación de EDF.
  - En el complemento: opción `mode_demo`, con una base separada `linky_tic_demo`. No se lee ni escribe nada en Home Assistant, y se muestra un banner «Mode démo».
  - En un PC: `python -m linky_tic.demo`, con un PostgreSQL portátil en una carpeta temporal, en http://localhost:8099.
- **Corregir la base** (pestaña Estado):
  - imponer el color Tempo de un día, con prioridad sobre el contador y reversible;
  - mostrar y borrar las lecturas de un periodo;
  - recalcular un periodo.
  Cada corrección queda registrada y va seguida de un recálculo.
- **Acceso completo** a la base: opción `admin_password` (usuario `linky_admin`, lectura y escritura, puerto 5432) para pgAdmin o DBeaver.
- **Guardar la base** (pestaña Estado):
  - descarga de una exportación `linky_tic_….sql.gz` (`pg_dump`);
  - restauración desde ese fichero, todo o nada, tras una copia de la base actual;
  - envío automático por **WebDAV** (Synology, Nextcloud, ownCloud…), con ajuste de la frecuencia y rotación de las copias.

## 0.4.0-beta17

- **README completo**: presentación y ventajas, requisitos (Zigbee2MQTT o ZHA), instalación, opciones, primeros pasos, precios y facturas, colores Tempo, historial de EDF, exportaciones InfluxDB, VictoriaMetrics, Grafana y JC144, copias de seguridad, limitaciones, desarrollo.
- **Documentación del complemento** (pestaña Documentación) actualizada: color de mañana por RTE, tema, introducción de precios sin IVA de una factura, desglose de la factura, opciones `url_catalogue`, `rte_tempo`, `grafana_password` y `debug`.
- Descripción del complemento reescrita.

## 0.4.0-beta16

- **Color de mañana leído directamente en RTE**, sin depender de otra integración: el complemento consulta los datos abiertos públicos de RTE (`tempoLight`, la fuente de la página «Calendrier Tempo» de services-rte.com, sin cuenta ni clave), cada 15 min de 10 h a medianoche mientras el color no esté publicado, y si no cada hora. Opción «Color de mañana publicado por RTE» (activada por defecto).
- Se retira la opción «Color de mañana anunciado por RTE» de la beta15 (entidad de otra integración).
- **Ninguna dependencia de otra integración**: se retira la opción «Prefijo de las entidades de precio Tempo», que rellenaba la tabla en el primer arranque con entidades de precio externas. En el primer arranque, el registro invita a elegir la oferta en Contrat → Mon offre.
- Entre medianoche y las 6 h, «mañana» designa correctamente el día Tempo que empieza a las 6 h.
- **Nuevo tema «verde brillante»**, oscuro y claro, en lugar del antiguo tema azul: tarjetas de cristal con reflejo verde, botones verdes brillantes, horas valle en verde y horas punta en ámbar. Elección arriba a la derecha: **Auto** (sigue el modo oscuro o claro de Home Assistant), **Sombre** o **Clair**, recordado en el navegador.

## 0.4.0-beta15

- **Color de mañana desde el anuncio de RTE**: el contador solo recibe el color del día siguiente de Enedis a las 20 h (y a veces nunca). La nueva opción «Color de mañana anunciado por RTE» (una entidad de color Tempo del día siguiente) lo proporciona desde las 10:40 aproximadamente, mostrado «Blanc (annonce RTE)». El del contador tiene prioridad en cuanto llega. El anuncio solo se tiene en cuenta si la entidad se actualizó ese mismo día, y de 6 h a medianoche.

## 0.4.0-beta14

- **Introducción de los precios de una factura** (pestaña Contrato, «Saisie manuelle d'une grille»):
  - cada tabla fechada puede llevar los seis precios del kWh, el **término fijo mensual**, o ambos (por ejemplo solo un cambio de término fijo);
  - **precios sin IVA, como en la factura**: el complemento añade el impuesto especial y el IVA vigentes en la fecha de inicio, y la CTA mensual al término fijo. Muestra los precios con IVA utilizados;
  - la lista de tablas muestra el término fijo de cada una; «Reprendre» lo copia, «Supprimer» retira la tabla y su término fijo.
- **Término fijo prorrateado por días** cuando cambia a mitad de mes (Mensual, detalle de facturación).
- **Tipos impositivos históricos** prerrellenados: impuesto especial de 0,1 c€/kWh (2022) a 3,085 c€/kWh (febrero de 2026), e IVA del término fijo del 5,5 % hasta el 31 de julio de 2025. Los costes calculados a partir de precios sin IVA y el detalle de impuestos son correctos en todo el historial.

## 0.4.0-beta13

- **Icono y logotipo** del complemento (`icon.png`, `logo.png`), mostrados en la tienda y en la página del complemento en HAOS.

## 0.4.0-beta12

- **Importación del historial de EDF** (pestaña Estado): se deja el archivo «Télécharger mes données» del área de cliente de EDF (`mes-donnees-elec-….zip`) tal cual, o sus CSV. Contiene hasta 3 años de historial, anterior al ZLinky.
  - **Curva**: la curva semihoraria de Enedis reconstruye los registros Tempo, media hora a media hora. El color de cada día viene de los registros de EDF, y las horas valle son las de Tempo (22 h – 6 h).
  - **Antes de la curva** (EDF solo da 2 años), una lectura diaria tomada de los registros de EDF, precisa al kWh.
  - **Días sin curva**: completados con los registros de EDF.
  - **Empalme sin saltos** con la primera lectura del ZLinky, cuyos datos nunca se sustituyen. Una nueva importación sustituye a la anterior.
  - **Tras la importación**, todo se recalcula (días, costes, curva de 30 min, potencia máxima de EDF), y las estadísticas de Energía y las exportaciones vuelven a empezar desde el origen.
  - **Informe** y control con `ma-conso-quotidienne` (redondeado al kWh). Con un archivo real de 3 años: diferencia media de 0,33 kWh por día, y total de 2025 idéntico al de EDF.

## 0.4.0-beta11

- **Desglose estimado de la factura** (página Mensual), como en la factura: energía sin IVA (suministro y acceso), impuesto especial sobre la electricidad, término fijo sin IVA (CTA incluida) e IVA, con su proporción y el total con IVA. Los importes abarcan el periodo de facturación elegido, desde su día de inicio hasta ayer. Como los precios llevan IVA, estos impuestos ya están incluidos en el total.
- **Tipos impositivos fechados** (tabla `taux_taxes`, migración 005): impuesto especial en c€/kWh sin IVA, IVA sobre el consumo y sobre el término fijo, ajustables en la página Mensual. Por defecto, los valores de las tablas de EDF a 15 de septiembre de 2026: impuesto especial 3,062 c€/kWh sin IVA, IVA 20 %.

## 0.4.0-beta10

- **Exportación para el comparador de ofertas de JC144** ([EDF_Simulateur_Prix](https://github.com/JC144/EDF_Simulateur_Prix)): pestaña Curva 30 min, botón «Télécharger le CSV», sobre un periodo a elegir. El fichero `conso-courbe-30min_<PRM>_<inicio>-<fin>.csv` reproduce exactamente el formato de su script de exportación de Enedis: hora local de fin de la media hora, potencia media en W. El simulador lo reconoce por su nombre, sin ajustes.
  - **Solo días completos**, siempre 48 líneas, porque el simulador deduce el paso del número de puntos del día. En los cambios de hora, las medias horas que no existen valen 0 W, y las que existen dos veces se agrupan: se conserva la energía del día.

## 0.4.0-beta9

Corrección del catálogo:
- **Catálogo**: las dos tablas Enercoop «FlexiWatt Nuit & Week-end» (26/02/2026 y 01/08/2026) pasan del tipo `HC_HP` a `HC_NUIT_WEEKEND`, con precios de fin de semana iguales al precio HC. Antes, el fin de semana se contaba como horas punta, cuando esta oferta lo factura entero como horas valle.
- **Verificación**: un aviso señala un tipo incoherente con el nombre de la oferta: nombre que evoca el fin de semana sin tipo de fin de semana, u opción Flex clasificada como SEASONAL. En el modo IA, una oferta así aparece desmarcada por defecto.

## 0.4.0-beta8

- **Pestaña Exports**: envío a **InfluxDB** (1.8: base y usuario; 2.x: organización, bucket y token) y a **VictoriaMetrics** (etiqueta `db`, Basic Auth opcional), en formato «line protocol».
  - **Datos a elegir**: días (kWh por color y tarifa, costes, potencia máxima), horas (por color y tarifa) y curva de 30 min. Medidas: `linky_tic_jour`, `linky_tic_heure`, `linky_tic_courbe`.
  - **Envío automático** con la frecuencia elegida (15 min como mínimo): todo el historial la primera vez, y después los 3 últimos días en cada pasada.
  - **Botones**: probar la conexión, exportar ahora, reenviar todo, ver las métricas presentes.
  - **Secretos**: las contraseñas y tokens nunca se devuelven a la interfaz.
- **Acceso de solo lectura para Grafana** a PostgreSQL: opción `grafana_password` (usuario `grafana_ro`, base `linky_tic`, puerto 5432 que hay que indicar en Red). La tabla interna `etat`, que contiene los secretos de las exportaciones, sigue cerrada.
- **Puerto 8100**: acceso directo a la interfaz sin pasar por el ingress, sin contraseña. Desactivado por defecto (sección Red).

## 0.4.0-beta7

- **Horas valle y punta según el contador**: la tarifa (HC o HP) y el color de cada media hora vienen del registro que realmente ha subido, y ya no de los horarios Tempo (22 h – 6 h). La curva de 30 min, su fondo gris y el atributo `curves` del sensor siguen así las franjas programadas por Enedis en el Linky, incluidas las franjas estacionales de la reforma de las horas valle. Los horarios Tempo solo sirven ya de respaldo, para una media hora sin consumo medido. Los kWh HC/HP diarios y los costes ya venían de los registros: no cambian.

## 0.4.0-beta6

- **Tipo de oferta FLEX** (opción Flex de EDF): la categoría de cada día (Normal, Sobriedad, Bonus) se fija día a día, como Tempo, con seis precios (`flex_<normal|sobriete|bonus>_<hc|hp>`). Clasificarla como SEASONAL (temporada baja y alta) no reflejaría su funcionamiento y no dejaría sitio a los días Bonus. La verificación reconoce el tipo y se muestra en la pestaña Ofertas. El prompt del modo IA pide usarlo y reserva SEASONAL para las verdaderas temporadas del calendario. Una oferta FLEX se puede consultar, pero aún no se aplica al cálculo de costes: antes harán falta lecturas de la TIC de un contador en opción Flex.
- Catálogo incluido con el complemento actualizado: 211 tablas, con la contribución n.º 1 (EJP y tres ofertas Vert Électrique de EDF).

## 0.4.0-beta5

- **Mon offre** (pestaña Contrato): se listan todas las ofertas activas de la comercializadora, en dos grupos. Las «Offres Tempo» se pueden aplicar; las «Autres offres» solo se consultan. Para cualquier oferta se puede elegir la potencia y ver sus precios e historial. Antes solo aparecían las ofertas Tempo: en las comercializadoras sin Tempo, la lista solo contenía «aucune offre Tempo» y la potencia quedaba vacía.
- El botón «Appliquer cette offre» aparece en gris cuando la oferta no puede aplicarse a un contador Tempo, con la explicación debajo. La potencia del contador sigue preseleccionada al cambiar de comercializadora.

## 0.4.0-beta4

- **Fuente de cada tabla**: la fuente de una contribución (enlaces a las tablas oficiales, fecha de la consulta) la lleva cada una de las tablas añadidas. Ya no sustituye la fuente de todo el fichero de la comercializadora, que hasta entonces conservaba la mención de sus otras tablas. La pestaña Ofertas la muestra bajo cada oferta, con enlaces clicables.

## 0.4.0-beta3

Contribuciones al catálogo, tras una primera prueba real (issue n.º 1 del repositorio linky-tic-offres):
- **Una casilla por oferta** en el informe de verificación. «Appliquer chez moi» y «Proposer au catalogue commun» solo toman las ofertas marcadas; sus botones indican el número tomado. Por defecto, las ofertas ya conocidas y las sospechosas aparecen desmarcadas y con ⚠️ (precio aislado en una potencia, campos ignorados, HC/HP invertidos, término fijo decreciente). Ya no hace falta editar el JSON a mano para descartar una oferta.
- **Avisos agrupados**: un mismo mensaje para varias potencias de una oferta cabe en una línea, por ejemplo «Zen Estival, 3, 6, 9 … 36 kVA (9 potencias): campos ignorados …». También en el informe del repositorio público, que ahora muestra la columna «Reprises de la grille existante».

## 0.4.0-beta2

Contribuciones al catálogo: conclusiones a partir de una respuesta real de IA (Manus, ofertas de EDF).
- **Una contribución ya nunca retira una potencia.** Una tabla que da menos potencias que la existente, por ejemplo solo 3 y 6 kVA porque las demás están «en extinción» para nuevas altas, conserva las potencias ausentes con sus precios actuales. Antes, la fusión las borraba, aunque los clientes existentes las siguen pagando. La verificación nombra esas potencias, y la tabla muestra una columna «Reprises de la grille existante».
- **Verificación reforzada**: señala un precio aislado en una sola potencia cuando las demás comparten el mismo valor (probable error de copia), y un término fijo que baja cuando sube la potencia.
- **«Déjà connue»**: una tabla con las mismas potencias y precios se reconoce como tal, aunque la IA le haya añadido un «warning».
- **Prompt del modo IA**: precisa que nunca hay que retirar una potencia que se sigue pagando, y que no hay que inventar un campo para una oferta con más precios de los que prevé su tipo (horas «super valle»).

## 0.4.0-beta1

Elección de comercializadora y oferta, y contribuciones al catálogo colectivo.
- **Catálogo de ofertas**: 15 comercializadoras y 207 tablas, con historial. Se publica en el repositorio público [linky-tic-offres](https://github.com/Marlboro62/linky-tic-offres). Se incluye con el complemento y se descarga una vez al día (opción `url_catalogue`).
- **Pestaña Contrato, «Mon offre»**: elección de comercializadora, oferta y potencia (la del contador por defecto). El complemento aplica los precios y el término fijo de cada periodo, historial incluido, y recalcula todos los costes. Para una oferta renombrada (Tarif Bleu → Tempo en EDF), se conservan las tablas anteriores. Como el contador está en Tempo, solo se aplican las ofertas Tempo.
- **Término fijo fechado** (tabla `abonnement`): la página Mensual toma el de la oferta, y si no el introducido con la cuota.
- **Pestaña Ofertas**: consulta del catálogo por comercializadora y por tipo, tablas finalizadas incluidas.
- **Modo IA**: prompt con el formato del catálogo, con las ofertas ya conocidas. El JSON pegado se verifica (tipos, campos, precios verosímiles, HC más caro que HP) y se compara con el catálogo. Después se puede:
  - **Appliquer chez moi**: añadido inmediato al catálogo local, reversible;
  - **Proposer au catalogue commun**: issue prerrellenada en el repositorio público, validada por un moderador.

## 0.3.0

Nueva página **Mensual**: el balance de cada mes del periodo de facturación, comparado con la cuota cobrada por la comercializadora.
- Cuota y término fijo mensual con IVA introducidos en la página, con el primer mes al que afectan (nuevo calendario: nueva línea). Se guardan en la base (tabla `mensualite`).
- Para cada mes: días de datos, kWh (HC/HP), días Azul/Blanco/Rojo, coste del consumo, término fijo, total, cuota, diferencia, saldo acumulado.
- Estado: **Économie** (total al menos un 5 % por debajo de la cuota), **Normal**, **Dépassement** (más de un 5 % por encima).
- Un mes incompleto, o el mes en curso, se estima en proporción a los días conocidos.
- Saldo a la fecha y regularización estimada al final del periodo (meses por venir al coste medio de los meses conocidos).
- El periodo sigue el «inicio de periodo» de la página Consumo (por ejemplo 13/10).

## 0.2.0

Nueva página **Consumo**, en kWh o en euros (selector arriba de la página):
- una tarjeta por año, o por periodo a partir de una fecha elegida (por ejemplo el 13/10 para una factura del 13 de octubre al 12 de octubre), con la evolución frente al mismo periodo del año anterior, HC/HP, media diaria o precio medio del kWh;
- reparto HC/HP y por color Tempo del periodo elegido (días, HC, HP, total, proporción);
- comparación mensual por año natural (barras) y evolución mensual por periodo (curvas);
- HC/HP por mes en 12 meses móviles, o los 12 meses anteriores;
- picos de potencia máxima por año, con la potencia contratada.

Gráficos: graduaciones redondeadas.

## 0.1.2

- Colores Tempo: un valor de STGE o de LTARF republicado al volver el ZLinky (tras «unavailable» o «unknown») ya no fija el color del día. Según la documentación del ZLinky, STGE, LTARF y SMAXSN-1 son de solo lectura (no notificables): Home Assistant puede entonces republicar un valor de la víspera.

## 0.1.1

- Potencia máxima: calculada a partir de SMAXSN. El ZLinky no republica SMAXSN-1, que puede quedarse congelado varios días (4160 VA del 6 al 8 de diciembre, cuando el máximo del 6 era 5790 VA); ya solo sirve de respaldo, para un día sin lectura de SMAXSN, y solo si ha cambiado.
- Al arrancar, se borra la potencia máxima calculada en la 0.1.0 y se recalculan todos los días (importación completa relanzada, sin duplicados).
- Panel principal: ya no queda un «·» suelto al final de línea cuando no se conoce la evolución anual.

## 0.1.0

Primera versión.

- Lectura de las entidades del LiXee ZLinky (ZHA) por la API WebSocket de Home Assistant, en tiempo real.
- Importación del historial de Home Assistant en el primer arranque (estadísticas de los registros, historial detallado), y recuperación en cada reinicio.
- Base PostgreSQL integrada en `/data`, nunca purgada.
- Días HC/HP por color Tempo, colores Tempo (STGE, LTARF, registros), costes con tabla de precios fechada, potencia máxima con su hora, curva de 30 min (CCASN).
- Sensor para la tarjeta content-card-linky-new.
- Estadísticas externas para el panel de Energía.
- Interfaz web en francés por ingress.
