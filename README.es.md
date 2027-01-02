<p align="center">
  🇫🇷 <a href="README.md">Français</a> · 🇬🇧 <a href="README.en.md">English</a> · 🇩🇪 <a href="README.de.md">Deutsch</a> · 🇪🇸 <strong>Español</strong> · 🇷🇺 <a href="README.ru.md">Русский</a> · 🇸🇦 <a href="README.ar.md">العربية</a>
</p>

<p>
  ☕ <strong>Si este complemento te resulta útil, puedes apoyar el proyecto:</strong>
</p>

<div style="white-space: nowrap; line-height: 0;">
  <a
    href="https://www.buymeacoffee.com/Marlboro62"
    target="_blank"
    rel="noopener noreferrer"
    style="display: inline-block; text-decoration: none; vertical-align: middle;"
  ><img
    src="https://img.buymeacoffee.com/button-api/?text=Buy%20me%20a%20coffee&emoji=%E2%98%95&slug=Marlboro62&button_colour=FF5F5F&font_colour=ffffff&font_family=Cookie&outline_colour=000000&coffee_colour=FFDD00"
    alt="Invítame a un café"
    height="45"
    style="display: block; border: 0;"
  ></a>&nbsp;&nbsp;<a
    href="https://ko-fi.com/M4M2QL45X"
    target="_blank"
    rel="noopener noreferrer"
    style="display: inline-block; text-decoration: none; vertical-align: middle;"
  ><img
    src="https://storage.ko-fi.com/cdn/kofi6.png?v=6"
    alt="Apoyar el proyecto en Ko-fi"
    height="45"
    style="display: block; border: 0;"
  ></a>
</div>

<p align="center"><img src="linky_tic/logo.png" alt="Linky TIC" width="250"></p>

# Linky TIC

[![Versión](https://img.shields.io/github/v/release/Marlboro62/linky-tic-addon?label=versi%C3%B3n&color=41BDF5)](linky_tic/CHANGELOG.es.md)
[![Licencia](https://img.shields.io/badge/licencia-uso%20personal-lightgrey.svg)](LICENSE)
[![CI](https://img.shields.io/github/actions/workflow/status/Marlboro62/linky-tic-addon/build.yml?branch=main&label=CI)](https://github.com/Marlboro62/linky-tic-addon/actions/workflows/build.yml)
[![Home Assistant OS](https://img.shields.io/badge/Home%20Assistant-add--on-41BDF5.svg)](https://www.home-assistant.io/addons/)
![Arquitecturas](https://img.shields.io/badge/arch-amd64%20%7C%20aarch64-blue.svg)
[![Actividad de commits](https://img.shields.io/github/commit-activity/y/Marlboro62/linky-tic-addon)](https://github.com/Marlboro62/linky-tic-addon/commits/main)
[![Demo en línea](https://img.shields.io/badge/demo-en%20l%C3%ADnea-4ade80.svg)](https://marlboro62.github.io/linky-tic-addon/demo/)

Complemento (add-on) de Home Assistant que sigue **tu consumo eléctrico Tempo a partir únicamente de la TIC del contador Linky**, leída por un **LiXee ZLinky**. Ofrece el consumo diario, las horas valle y punta por color, los costes, la potencia máxima, la curva de carga semihoraria, el seguimiento de las cuotas mensuales y el desglose estimado de la factura.

> **Sobre esta traducción.** Linky es el contador inteligente del gestor de red francés Enedis, y el complemento está pensado para las tarifas eléctricas francesas (EDF Tempo, EJP, horas valle…). **La interfaz del complemento está en francés.** Los nombres de pestañas y botones se indican abajo en francés y en negrita, para que los encuentres en pantalla.

[![Añadir el repositorio a Home Assistant](https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg)](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2FMarlboro62%2Flinky-tic-addon)

---

## Vista general

### 🌐 [Probar la demo en línea](https://marlboro62.github.io/linky-tic-addon/demo/)

La interfaz completa, en tu navegador, sin instalar nada: un año de **datos ficticios** (PRM `00000000000000`), todas las pestañas, congeladas en el momento de la captura. Las acciones (guardar, importar, publicar…) están desactivadas.

Capturas del **modo demo** (datos ficticios, PRM `00000000000000`). Puedes lanzar la misma demo en el complemento o en un PC, consulta [Modo demo](#modo-demo).

| Panel principal | Consumo |
|---|---|
| ![Panel principal](docs/captures/accueil.png) | ![Consumo](docs/captures/conso.png) |
| **Vista mensual y cuota** | **Comparativa de ofertas** |
| ![Mensual](docs/captures/mois.png) | ![Comparativa](docs/captures/comparatif.png) |
| **Red: Tempo, EJP, PP, EcoWatt, carbono** | **Potencia contratada** |
| ![Red](docs/captures/reseau.png) | ![Potencia](docs/captures/puissance.png) |
| **Curva de 30 min** | **Importaciones, correcciones, copias de seguridad** |
| ![Curva de 30 min](docs/captures/courbe.png) | ![Importaciones, correcciones, copias de seguridad](docs/captures/etat.png) |
| **Días** | **Producción solar y recompra** |
| ![Días](docs/captures/jours.png) | ![Producción solar y recompra](docs/captures/production.png) |
| **Contrato y tablas de precios** | **Catálogo de ofertas** |
| ![Contrato y tablas de precios](docs/captures/prix.png) | ![Catálogo de ofertas](docs/captures/offres.png) |
| **Exportaciones: InfluxDB, VictoriaMetrics, MQTT** | **Consumo por aparato** |
| ![Exportaciones: InfluxDB, VictoriaMetrics, MQTT](docs/captures/exports.png) | ![Consumo por aparato](docs/captures/appareils.png) |
| **Etiqueta energética estimada** | |
| ![Etiqueta energética estimada](docs/captures/etiquette.png) | |

---

## Por qué Linky TIC

| | Linky TIC | Servicio en línea (API de Enedis) |
|---|---|---|
| Fuente | El propio contador, por la TIC | Datos de Enedis, al día siguiente |
| Retraso | Tiempo real | Al día siguiente |
| Cuenta, consentimiento, cuota | Ninguno | Cuenta, consentimiento de Enedis, cuotas |
| Valle/punta por color | Registros reales del contador (EASF01 a 06) | A menudo simulados a partir de la curva |
| Color Tempo | Registro STGE del contador, si no datos abiertos de RTE | Servicio de terceros |
| Historial | Base PostgreSQL local, nunca purgada | Depende del servicio |
| Dependencias | Ninguna otra integración | Pasarela, cuenta, token |

En resumen:
- **Todo se queda en casa**: las lecturas y los cálculos se guardan en una base PostgreSQL integrada, incluida en las copias de seguridad de Home Assistant.
- **Exacto al kWh**: sobre un año de facturas EDF Tempo, la diferencia es de 2 kWh sobre 4.067 kWh y de 1,68 € sobre 861 € IVA incluido.
- **Historial completo**: el archivo «Télécharger mes données» de EDF cubre los días anteriores al ZLinky, hasta 3 años atrás.
- **Compatible**: el sensor publicado sigue el formato esperado por la tarjeta [content-card-linky-new](https://github.com/Marlboro62/content-card-linky-new), y el complemento alimenta el panel de Energía de Home Assistant.

---

## Funciones

### Interfaz (panel «Linky TIC» de la barra lateral)

| Pestaña | Contenido |
|---|---|
| **Accueil** (panel principal) | Ayer, la semana, el mes y el año, la potencia máxima de ayer y los últimos 30 días por color y tarifa |
| **Consommation › Années, Mois** (consumo) | Totales **por año natural** y, debajo, **por periodo de contrato** (reiniciado cada año en la fecha del contrato, p. ej. el 13/10), en kWh o €, con: evolución frente al año anterior, reparto valle/punta y por color, comparaciones mensuales, valle/punta en 12 meses y picos de potencia |
| **Consommation › Jours** (días) | Detalle diario por color y tarifa, exportable a CSV |
| **Consommation › Courbe 30 min** (curva 30 min) | Curva de carga del Linky (CCASN), con exportación para el **comparador de ofertas de JC144** |
| **Consommation › Appareils** (aparatos) | kWh y coste de **cada aparato** del panel Energía de Home Assistant, por contrato, por año natural o en un periodo libre, con detalle valle/punta y por color Tempo. Opcional: opción `page_appareils` |
| **☀️ Production** (producción) | Con paneles solares: **autoconsumo** (producción, exportación, tasa, ahorro); producción por día, mes y **año de contrato**, e **ingresos de la compra EDF OA** según tus tarifas fechadas |
| **Budget › Bilan mensuel** (mensual) | Cada mes comparado con la **cuota pagada** (estado Ahorro, Normal o Exceso, saldo acumulado, regularización estimada) y **desglose estimado de la factura** (energía sin IVA, impuesto especial, término fijo, IVA) |
| **Budget › Mon offre** (contrato) | Elección de comercializadora, oferta y potencia del catálogo, con todo el historial de precios y términos fijos, o introducción manual de los precios de una factura (con o sin IVA) |
| **Budget › Comparer** (comparativa) | Tu consumo real valorado al precio actual de **cada oferta del catálogo** (Base, valle/punta, Tempo, EJP, fin de semana, estacionales, Flex), término fijo incluido, ordenado de la más barata a la más cara. **Tu oferta aparece situada en la clasificación**, con la diferencia en el periodo y **por cuota** |
| **Budget › Catalogue** (ofertas) | Catálogo colectivo de ofertas y **modo IA** para proponer nuevas |
| **Tempo et réseau** (red) | **Tempo** (hoy, mañana, días restantes de la temporada), **EJP** (calendario de EDF, días activados y restantes), **días PP** (periodos punta de RTE), **EcoWatt** hora a hora, **intensidad de carbono** de la red (éCO2mix, parte fósil, mínimo y máximo en 24 h, CO₂ del hogar) y **estado de los servicios de Enedis** |
| **Logement › Étiquette énergie** (etiqueta energética) | Nota estimada de A a G según tu consumo real, la superficie, la calefacción (eléctrica, leña, gas, gasóleo…) y el agua caliente. **No es un DPE oficial** |
| **Logement › Puissance** (potencia máx.) | Potencia máxima de cada día y su hora, comparada con la potencia contratada |
| **Réglages › Exports** | Envío a **InfluxDB** (1.8 y 2.x), **VictoriaMetrics** y un **bróker MQTT** (todos los datos en JSON), con un visor de los mensajes publicados |
| **Réglages › Compteur, Données et sauvegardes** (estado) | Contador, base, **importación del historial de EDF o Enedis**, **correcciones** de la base, **exportación, restauración y envío automático** de la base, sensor publicado, registro |
| **Réglages › Aide et contact** | Avisar de un problema, proponer una idea, contactar con el autor o apoyar el proyecto |

La cabecera muestra el color de hoy y de mañana, un posible día rojo ya anunciado, el estado de la TIC, la tarifa actual y la carga respecto a la potencia contratada. Las páginas se agrupan en menús, **arriba o a la izquierda** a elección. Un botón arriba a la derecha ajusta el tema: automático (sigue a Home Assistant), oscuro o claro.

### En Home Assistant

- **Sensor** `sensor.tic_linky_<PRM>_consumption`, con el formato esperado por la tarjeta `content-card-linky-new`: consumo diario, valle/punta, costes, potencia máxima, curva de 30 min y colores Tempo.
- **Notificaciones** (pestaña **Réglages › Alertes**): día Tempo rojo o blanco mañana, día PP o EJP mañana, EcoWatt naranja o rojo, cuota superada, potencia cercana al límite (máximo del día por encima de un umbral ajustable), ZLinky silencioso. Cada alerta se envía una sola vez, como notificación persistente o a la aplicación móvil (`notify.mobile_app_…`).
- **Fin de la temporada Tempo** (pestaña **Tempo et réseau**): proporción de los próximos días laborables que serán rojos hasta el 31 de marzo (y de los posibles días blancos), según los días restantes.
- **Potencia contratada** (pestaña **Logement › Puissance**): máximo anual, días por encima del 90 % y del 100 %, consejo (mantener, bajar o subir un escalón) y diferencia anual de término fijo de tu oferta.
- **Panel de Energía**: estadísticas externas `linky_tic:conso_<color>_<hc|hp>` (kWh) y `linky_tic:cout_<color>_<hc|hp>` (€). Dan seis fuentes de consumo, cada una con su coste.

---

## Modo demo

Para probar o mostrar Linky TIC sin ZLinky, con **un año de datos ficticios**: un calendario Tempo creíble (22 días rojos, 43 blancos), un hogar de 9 kVA con calefacción eléctrica, la oferta EDF Tempo del catálogo y cuotas mensuales. Un aviso recuerda que todo es ficticio, con el PRM `00000000000000`.

- **En línea**: [marlboro62.github.io/linky-tic-addon/demo](https://marlboro62.github.io/linky-tic-addon/demo/), sin instalar nada (instantánea congelada, acciones desactivadas).
- **En el complemento**: marca la opción `mode_demo` y reinicia. Los datos van a una base separada (`linky_tic_demo`): tu base real no se toca, y no se lee ni escribe nada en Home Assistant. Desmarca la opción para recuperar tus datos.
- **En un PC** (Python 3.12), desde el repositorio:
  ```powershell
  cd linky_tic\app
  py -3.12 -m venv ..\..\.venv
  ..\..\.venv\Scripts\python -m pip install -e ".[dev]"
  ..\..\.venv\Scripts\python -m linky_tic.demo
  ```
  Después abre http://localhost:8099. Un PostgreSQL portátil (`pgserver`) arranca en una carpeta temporal, que se borra al salir (Ctrl+C). Generar el año de datos lleva menos de un minuto. Para usar tu propio PostgreSQL: `LINKY_TIC_DEMO_DSN=postgresql://…`. Para cambiar el puerto: `PORT_WEB`. Para añadir paneles solares ficticios (pestaña Producción): `LINKY_TIC_DEMO_SOLAIRE=1`.

---

## Requisitos

- Un Linky en **modo TIC estándar** y un **LiXee ZLinky** emparejado en **Zigbee2MQTT** o **ZHA**.
- Las entidades del ZLinky **activadas** en Home Assistant (algunas están desactivadas por defecto):

  | Valor TIC | Función | Entidad por defecto (Zigbee2MQTT, dispositivo llamado `lixee`) |
  |---|---|---|
  | EASF01 a EASF06 | Registros Azul valle, Azul punta, Blanco valle, Blanco punta, Rojo valle, Rojo punta | `sensor.lixee_easf01` … `sensor.lixee_easf06` |
  | EAST | Registro total | `sensor.lixee_east` |
  | LTARF, NGTF | Tarifa en curso, nombre del calendario | `sensor.lixee_current_price`, `sensor.lixee_current_tarif` |
  | STGE | Registro de estado (color de hoy y de mañana) | `sensor.lixee_status_register` |
  | SMAXSN, SMAXSN-1 | Potencia máxima de hoy y de ayer | `sensor.lixee_smaxsn`, `sensor.lixee_smaxsn_1` |
  | SINSTS, CCASN | Potencia instantánea, curva de carga | `sensor.lixee_sinsts`, `sensor.lixee_ccasn` |
  | PREF, PRM | Potencia contratada, número de PRM | `sensor.lixee_pref`, `sensor.lixee_site_id` |

  Con ZHA, o si tu dispositivo tiene otro nombre, indica tus entidades en las opciones.
- El **recorder** de Home Assistant, activo por defecto: el historial ya registrado se importa en el primer arranque.

---

## Instalación

1. Añade el repositorio a Home Assistant con un clic:

   [![Añadir el repositorio a Home Assistant](https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg)](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2FMarlboro62%2Flinky-tic-addon)

   o a mano: **Ajustes › Complementos › Tienda de complementos › ⋮ › Repositorios**, y añade:
   ```
   https://github.com/Marlboro62/linky-tic-addon
   ```
2. Instala **Linky TIC**. Home Assistant descarga la imagen ya lista desde ghcr.io, sin construir nada (Home Assistant OS o Supervised, en amd64 o aarch64).
3. Revisa las opciones (ver abajo), arranca el complemento y activa **Mostrar en la barra lateral**.

**Actualizaciones**: **Tienda de complementos › ⋮ › Buscar actualizaciones**, e instala la nueva versión.

**Probar las betas** (opcional): añade el repositorio `https://github.com/Marlboro62/linky-tic-addon#beta` en la tienda. «Linky TIC (bêta)» se instala **junto a** la versión estable, con su propia base y sus propios ajustes. Para no escribir por duplicado, no publica ni el sensor de la tarjeta ni las estadísticas de Energía, salvo que actives esas opciones.

**Zigbee2MQTT en otro servidor**: con la opción `source: mqtt`, Linky TIC lee el ZLinky **directamente en el topic de Zigbee2MQTT** (por defecto `zigbee2mqtt/Lixee`), con el bróker y las credenciales de las opciones `zlinky_mqtt_*`. Home Assistant se sigue usando para el sensor, las estadísticas de Energía y las notificaciones.

**Proxmox (LXC)**: instala Linky TIC en un contenedor, con un solo comando y sin preguntas, con [linky-tic-proxmox](https://github.com/Marlboro62/linky-tic-proxmox/blob/main/README.es.md). La primera vez que abras la interfaz, la pestaña **Configuration** pregunta dónde leer el ZLinky (Zigbee2MQTT o Home Assistant); Home Assistant es opcional.

**Synology (DSM)**: Linky TIC se instala como un paquete en un NAS Synology. Descarga el archivo `.spk` de tu NAS en la [página de la versión 3.0.2](https://github.com/Marlboro62/linky-tic-addon/releases/tag/v3.0.2):

| Tu NAS | DSM | Archivo | Instalar antes |
|---|---|---|---|
| Procesador Intel o AMD de 64 bits | 7.0 y 7.1 | `…_dsm7.0-7.1_x86_64.spk` | **Docker** (Centro de paquetes) |
| Procesador ARM de 64 bits Realtek o Marvell, sin Docker | 7.2 y posteriores | `…_sans-docker_dsm7.2+_arm64.spk` | **Python 3.12**, de la fuente [SynoCommunity](https://packages.synocommunity.com/) |
| Procesador Intel o AMD de 64 bits | 7.2 y posteriores | Sin paquete: usa el `docker-compose.yml` de abajo en **Container Manager › Proyecto** (no probado) | **Container Manager** |

- En el **Centro de paquetes**, haz clic en **Instalación manual** y elige el archivo. DSM avisa de que el paquete no procede de Synology: es normal.
- Abre Linky TIC desde el menú de DSM o en `http://DIRECCION_DEL_NAS:8099`: la pestaña **Configuration** pregunta dónde leer el ZLinky. Home Assistant es opcional.
- Actualización: instala el nuevo archivo `.spk` de la misma forma; los datos y los ajustes se conservan. Antes de desinstalar, descarga la base (**Réglages › Données et sauvegardes › Sauvegarder la base**).
- Sin Docker, el envío de copias a un recurso **NFS** no está disponible.
- Probado con DSM 7.1.1 (con Docker) y DSM 7.4 (sin Docker).

**Docker (Home Assistant Container)**: sin Supervisor, Home Assistant no puede instalar complementos. Ejecuta Linky TIC en su propio contenedor, con este `docker-compose.yml`:

```yaml
services:
  linky-tic:
    image: ghcr.io/marlboro62/amd64-linky-tic:3.0.3  # Raspberry Pi de 64 bits: aarch64-linky-tic
    container_name: linky-tic
    restart: unless-stopped  # necesario: Linky TIC se reinicia tras un cambio de ajustes
    ports:
      - "8099:8099"
    volumes:
      - ./linky-tic:/data
```

- Ejecuta `docker compose up -d` y abre `http://DIRECCIÓN:8099`: la pestaña **Configuration** pregunta dónde leer el ZLinky. Para Home Assistant, indica su dirección y un token de acceso de larga duración (se crea en tu perfil).
- Las demás opciones de la tabla siguiente se escriben en `linky-tic/options.json`, por ejemplo `{"entite_easf01": "sensor.mi_indice"}` si tus entidades tienen otros nombres; después ejecuta `docker compose restart`.
- Actualización: pon el número de la [última versión estable](https://github.com/Marlboro62/linky-tic-addon/releases/latest) en `image` y vuelve a ejecutar `docker compose up -d`. La etiqueta `latest` sigue siempre la última versión estable.
- La interfaz se abre sin contraseña hasta que elijas una en **Réglages › Accès**. En cualquier caso, mantén el puerto 8099 en tu red local.

---

## Configuración (pestaña «Configuración» del complemento)

| Opción | Por defecto | Función |
|---|---|---|
| `entite_*` | `sensor.lixee_…` | Entidades del ZLinky (ver requisitos). `entite_eait` (producción) es opcional. |
| `entite_production` | vacío | Contador de energía (kWh) de tus paneles solares en Home Assistant. Vacío: los paneles del panel de Energía. |
| `nom_capteur` | vacío | Nombre del sensor publicado. Si está vacío: `sensor.tic_linky_<PRM>_consumption`. Mantén `linky_<PRM>_` en el nombre para que la tarjeta muestre el PRM. |
| `nb_jours` | 31 | Número de días en los atributos del sensor (de 7 a 365). |
| `prm` | vacío | PRM de 14 cifras, si la TIC no lo da (Eco-Devices…). Sustituye al de `entite_prm`. |
| `puissance_souscrite_kva` | vacío | Sustituye la potencia leída en PREF. |
| `publier_capteur` | sí | Publica el sensor con el formato de la tarjeta. |
| `publier_statistiques` | sí | Publica las estadísticas del panel de Energía. |
| `url_catalogue` | repositorio público | Catálogo colectivo de ofertas, descargado una vez al día. Vacío: solo el catálogo incluido en el complemento. |
| `rte_tempo` | sí | Lee el color de mañana en los datos abiertos públicos de RTE (sin cuenta). |
| `signaux` | sí | Pestaña **Tempo et réseau**: Tempo, EJP, EcoWatt, intensidad de carbono y estado de Enedis, leídos en la fuente sin cuenta. |
| `rte_ecowatt_cle` | vacío | Clave de la API de RTE «Ecowatt» (gratuita), opcional: sin ella, la previsión viene de monecowatt.fr. |
| `grafana_password` | vacío | Activa un acceso PostgreSQL de solo lectura para Grafana. |
| `admin_password` | vacío | Activa un acceso PostgreSQL de **lectura y escritura** (`linky_admin`) para pgAdmin o DBeaver. |
| `option_tarifaire` | `auto` | Opción del contador: `auto` (leída en NGTF), o forzada: `TEMPO`, `HC` (horas valle), `BASE`. Determina los registros leídos, la tabla de precios, las ofertas aplicables y los nombres de las entidades. |
| `source` | `ha` | Fuente de los valores del ZLinky: `ha` (entidades de Home Assistant) o `mqtt` (leídos directamente en Zigbee2MQTT). |
| `zlinky_mqtt_*` | vacío, 1883, `zigbee2mqtt/Lixee` | Fuente `mqtt`: bróker de Zigbee2MQTT (`zlinky_mqtt_hote`, `_port`, `_utilisateur`, `_mot_de_passe`, `_tls`) y topic del ZLinky (`zlinky_mqtt_topic`). |
| `mode_demo` | no | Ejecuta el complemento con un año de **datos ficticios**, en una base separada. |
| `debug` | no | Registro detallado. |

**Sección Red** (opcional):
- **8100**: acceso directo a la interfaz, sin pasar por Home Assistant con acceso completo incluso para un usuario no administrador. Se puede definir una **contraseña opcional** en **Réglages › Accès**. Ábrelo solo en una red local de confianza.
- **5432**: PostgreSQL para Grafana (`grafana_password`, solo lectura) o pgAdmin y DBeaver (`admin_password`, lectura y escritura).

---

## Primeros pasos

1. **Arranca el complemento.** Importa el historial de Home Assistant y después sigue el contador en tiempo real. La pestaña **Réglages › Compteur** muestra el progreso.
2. **Elige tu oferta** en **Contrat › Mon offre** (por ejemplo EDF · Tempo · 6 kVA). El complemento aplica los precios y términos fijos de cada periodo y recalcula todos los costes.
3. **Importa el historial de EDF** (opcional, pero recomendado): en el área de cliente de EDF, «Télécharger mes données» proporciona un archivo `mes-donnees-elec-….zip`. Déjalo tal cual en **Réglages › Données et sauvegardes › Importer l'historique EDF**.
4. **Introduce tus cuotas** en **Par mois › Mensualité et abonnement**. Cada línea vale desde su mes, y el mes de regularización se introduce a 0 €.
5. **Añade la tarjeta** a un panel:
   ```yaml
   type: custom:content-card-linky-new
   entity: sensor.tic_linky_<PRM>_consumption
   ```
6. **Panel de Energía**: en **Ajustes › Paneles › Energía › Añadir consumo**, añade las seis estadísticas `linky_tic:conso_…`, cada una con su coste `linky_tic:cout_…`.

### ¿Qué tarjeta elegir?

Con Linky TIC, empiece por la **Carte Enedis Linky New**: basta en la mayoría de los casos. Las demás son opcionales.

| Su necesidad | Tarjeta | Datos utilizados |
|---|---|---|
| Historial, costes, valle/punta, Tempo y potencia máxima | [Carte Enedis Linky New](https://github.com/Marlboro62/content-card-linky-new) | **Linky TIC** o MyElectricalData new |
| El día en curso en directo y la venta solar | [Cartes Linky TIC](https://github.com/Marlboro62/linky-tic-cards) | **Linky TIC**, con la exportación MQTT |
| Seguir un ZLinky **sin** el complemento Linky TIC | [Carte ZLinky](https://github.com/Marlboro62/ZLinky-Card) | ZLinky, directamente en Home Assistant |
| Conservar la tarjeta Linky clásica de MyElectricalData | [Carte Enedis Linky V2](https://github.com/Marlboro62/content-card-linky-v2) | MyElectricalData V1 o V2 |
| Potencia, factura, precios, EcoWatt… una tarjeta para cada uno | [Cartes Linky Énergie](https://github.com/Marlboro62/linky-energie-cards) | Sensores de Home Assistant |
| Ver lo que cuesta cada aparato | [Carte Linky Appareils](https://github.com/Marlboro62/linky-appareils-card) | Enchufes y contadores conectados |
| Seguir los paneles solares día a día | [Carte Linky Solaire](https://github.com/Marlboro62/linky-solaire-card) | Sensores de producción, importación y exportación |

---

## Precios, facturas e impuestos

### Catálogo de ofertas

Las ofertas vienen del repositorio público [linky-tic-offres](https://github.com/Marlboro62/linky-tic-offres), alimentado por los usuarios. Cubre unas quince comercializadoras y más de 200 tablas fechadas, en 9 tipos de oferta: BASE, HC_HP, TEMPO, EJP, SEASONAL, BASE_WEEKEND, HC_WEEKEND, HC_NUIT_WEEKEND y FLEX.

**Proponer una oferta con el modo IA** (pestaña **Offres**):
1. Elige la comercializadora, haz clic en **Mode IA** y copia el prompt en tu IA (ChatGPT, Claude, Manus…). El prompt ya contiene las ofertas conocidas, para obtener solo las novedades.
2. Pega la respuesta y haz clic en **Vérifier**. El complemento comprueba el formato, la verosimilitud de los precios y las diferencias con el catálogo.
3. **Appliquer chez moi** la usa enseguida, solo en tu instalación. **Proposer au catalogue commun** abre una issue prerrellenada en GitHub. Tras revisarla, las tablas llegan a todos.

### Precios de tus facturas

En **Contrat › Saisie manuelle d'une grille**, cada tabla tiene una fecha de inicio y vale hasta la siguiente. Contiene los seis precios del kWh, el término fijo, o ambos.
- **Precios con IVA**: como en la tarifa de la comercializadora.
- **Precios sin IVA, como en la factura**: copia los precios impresos (por ejemplo «Évolution au 01/02/26 : … à 0,0796 €/kWh»). El complemento añade el impuesto especial y el IVA vigentes en esa fecha, y la CTA al término fijo.

Para varias facturas, también puedes pegar las tablas de una vez, en el formato del catálogo, con **Offres › Mode IA › Appliquer chez moi**, y volver a aplicar la oferta en **Contrat**.

### Comparativa de ofertas

La pestaña **Comparatif** toma tu consumo real de los últimos 12 meses (o del periodo elegido), media hora a media hora. Lo valora al **precio actual** de cada oferta del catálogo, con el término fijo de tu potencia, y clasifica las ofertas de la más barata a la más cara:
- **tu oferta** (la aplicada en **Contrat**, o tu tabla introducida) aparece resaltada en su puesto;
- para cada oferta se da la **diferencia** con la tuya en el periodo y **por cuota**, y el panel propone la cuota que tendrías con la más barata;
- los botones de tipo (Base, HC/HP, Tempo…) filtran la tabla.

Las **horas valle de las ofertas HC/HP** son las de tu punto de suministro. Se **leen en tu contador**: el registro del distribuidor en STGE cambia en las horas valle fijadas por Enedis, sea cual sea tu oferta (últimos 30 días). También puedes introducirlas, por ejemplo `22:00-06:00` o `01:30-07:30, 12:30-14:30`. Para las ofertas EJP, la comparativa usa los **días EJP reales** del calendario de EDF (últimos 12 meses). Los días de sobriedad Flex y de punta estacional, desconocidos para el pasado, se toman iguales a los días rojos Tempo: esas ofertas se marcan con **≈**.

### Desglose de la factura

**Par mois** muestra el desglose estimado de la factura en el periodo elegido: energía sin IVA, impuesto especial sobre la electricidad, término fijo sin IVA (CTA incluida) e IVA. Los tipos impositivos están fechados desde 2022, incluido el IVA del 5,5 % del término fijo hasta el 31/07/2025. Puedes modificarlos en la misma página. El término fijo se prorratea por días cuando cambia a mitad de mes.

---

## Colores Tempo

El **color del día** es el del día Tempo, de 6 h a 6 h. Viene del registro **STGE** del contador, si no de **LTARF**. Para el historial, se deduce del registro que ha subido.

El **color de mañana** se obtiene de dos formas:
- **RTE** lo anuncia hacia las 10:40. El complemento lo lee en los datos abiertos públicos de RTE (la fuente de la página «Calendrier Tempo» de services-rte.com) y lo muestra como «Blanc (annonce RTE)».
- **El contador** solo lo recibe de Enedis **a las 20 h**, y algunos días nunca. En cuanto lo tiene, se muestra su color.

La tarifa de cada media hora la determina el registro del contador que sube. Las horas valle siguen pues exactamente al contador, incluso en las ofertas con franjas estacionales.

---

## Señales de la red (pestaña Tempo et réseau)

Cada señal se lee directamente en su fuente pública, sin cuenta y sin otra integración:

| Tarjeta | Fuente | Contenido |
|---|---|---|
| **Tempo** | RTE, datos abiertos | Color de hoy y de mañana, días azules, blancos y rojos usados y restantes de la temporada |
| **EJP** | EDF, API del sitio particulier.edf.fr | Hoy, mañana, días activados y restantes de la temporada (22 días del 1 de noviembre al 31 de marzo), últimos días EJP. Este calendario real sirve también para la comparativa de ofertas EJP |
| **Días PP** | RTE, señales PP del mecanismo de capacidad | Hoy, mañana y pasado mañana (PP, no PP, pendiente), próximo anuncio esperado, días señalados sobre 22 (6 de ellos antes del 31 de diciembre), fechas de la temporada y reglas de anuncio (D-2 a mediodía, D-1 a las 9:30, no PP la víspera a las 19 h; nunca fines de semana, festivos, 24 y 31 de diciembre) |
| **EcoWatt** | RTE | Señal hora a hora: producción descarbonizada, sin alerta, sistema tenso, posibles cortes. Sin cuenta: la previsión de D a D+3 leída como lo hace el sitio **monecowatt.fr** de RTE, y los días pasados en datos abiertos (ODRÉ). Cuando no se publica señal para un día, es «sin alerta», como en el sitio (marcado «par défaut»). Con una clave gratuita de la API de RTE «Ecowatt» (opción `rte_ecowatt_cle`), se usa la API |
| **Intensidad de carbono** | RTE éCO2mix, datos abiertos | gCO₂eq/kWh de la red francesa cada cuarto de hora, parte baja en carbono y fósil, mínimo y máximo en 24 h, curva horaria y CO₂ de tu consumo del día |
| **Estado de los servicios de Enedis** | Página DataHub de Enedis | Las 8 API Data Connect de producción. Una incidencia de Enedis no impide que Linky TIC funcione, porque lee el contador |

Los datos se releen cada 15 a 60 minutos según la fuente, y el botón **Actualiser** los relee al momento. Si una fuente no responde, la tarjeta conserva sus últimos datos y lo indica.

## Historial anterior al ZLinky (archivo de EDF)

El archivo «Télécharger mes données» del área de cliente de EDF contiene:

| Fichero | Uso |
|---|---|
| `mes-puissances-atteintes-30min` | Curva semihoraria de Enedis, de 2 años: los días se reconstruyen con la precisión de la TIC |
| `mes-index-elec` | Registros Tempo diarios, de 3 años: dan el color de cada día y cubren los días anteriores a la curva |
| `ma-puissance-max` | Potencia máxima de cada día |
| `ma-conso-quotidienne` | Solo control (valores redondeados al kWh) |

El historial enlaza **sin saltos** con las primeras lecturas del ZLinky, que nunca se sustituyen. Una nueva importación sustituye a la anterior. Los ficheros no salen del complemento.

### Sin ser cliente de EDF: ficheros diarios de Enedis

En el sitio de Enedis («Mon compte» › Mes données), descarga tus datos **diarios**: un fichero Excel `.xlsx`, o una hoja guardada en CSV (una línea `dd/mm/aaaa;valor` por día), y déjalo en **Réglages › Données et sauvegardes › Importer l'historique Enedis**. Valores en kWh o Wh, consumos o registros acumulados: todo se reconoce.

- El **consumo** se importa en la **opción base**. Con horas valle o Tempo, un total diario no puede repartirse entre valle y punta ni entre colores: usa mejor el archivo de EDF, que contiene la curva.
- La **producción inyectada** (paneles solares) se importa en todas las opciones.
- Solo se conocen los totales diarios: la curva y la potencia máxima de esos días quedan vacías. El registro se reconstruye hacia atrás desde la primera lectura del ZLinky (o de la importación de EDF), hasta el primer día que falta en el fichero.

## Producción solar y compra EDF OA

Si tu contador publica el **registro de inyección** (EAIT, venta de excedentes), aparece la pestaña **☀️ Production**: energía inyectada por día (de medianoche a medianoche), por mes y por **año de contrato** (de una fecha aniversario a la siguiente), con los **ingresos** del contrato de compra. La tarifa de un contrato OA se revisa cada año: introduce la fecha de puesta en servicio y una línea por tarifa con su fecha de efecto; cada día se paga a la tarifa vigente ese día.

Con la fuente `ha`, indica la entidad del registro de inyección en la opción `entite_eait`; con Zigbee2MQTT, se lee automáticamente. La exportación MQTT añade entonces la producción (hoy, ayer, mes, año de contrato), los ingresos y la **tarifa de compra**, utilizable como precio de venta en el panel de Energía de Home Assistant.

### Autoconsumo

El Linky no ve la energía solar que consumes directamente. Para conocerla, Linky TIC lee la producción de tus paneles en Home Assistant: los del panel de **Energía** se usan automáticamente; si no, indica su contador de energía (kWh) en la opción `entite_production` (varios contadores: separados por comas). La exportación sigue siendo el registro de inyección del Linky, `entite_eait`.

La página Production muestra entonces, por día, por mes y en el año: producción, exportación, energía **autoconsumida**, **tasa de autoconsumo**, **parte de tus necesidades** cubierta por el sol y **ahorro** al precio de tu oferta a la hora del consumo. El historial viene de las estadísticas de Home Assistant, hasta dos años. Se necesita una conexión a Home Assistant. Con una batería, la energía almacenada cuenta como autoconsumida.

---

## Exportaciones

### InfluxDB y VictoriaMetrics (pestaña Exports)

Las medidas usan el «line protocol» de InfluxDB, que VictoriaMetrics acepta en `/write`:

| Medida | Contenido |
|---|---|
| `linky_tic_jour` | Un punto por día, a medianoche hora de París: kWh, valle/punta, costes, potencia máxima (tags `prm`, `couleur`) |
| `linky_tic_heure` | Un punto por hora, color y tarifa: `kwh`, `cout` |
| `linky_tic_courbe` | Un punto por media hora: `puissance_w`, `kwh`, `cout` (tags `tarif`, `couleur`) |

Parámetros que hay que indicar:
- **InfluxDB 1.8**: URL, base, usuario y contraseña.
- **InfluxDB 2.x**: URL, organización, bucket y token.
- **VictoriaMetrics**: URL (por ejemplo `http://victoria-metrics:8428`), y usuario y contraseña si hace falta.

El primer envío transmite todo el historial. Después, los últimos 3 días se reenvían en cada pasada, como mínimo cada 15 minutos. Los botones **Tester la connexion** y **Exporter maintenant** comprueban la configuración.

### Sensores sin MQTT

La tarjeta **Capteurs Home Assistant** (pestaña Exports) crea unos sesenta sensores, incluso sin bróker: **MQTT**, **Direct** (escritos por el complemento, nada que instalar) o **YAML** (texto para pegar en `configuration.yaml`). Por defecto no se añade ninguno. Detalles en la [documentación](linky_tic/DOCS.md) (en francés).

### MQTT

En la tarjeta **MQTT** de la pestaña **Réglages › Exports**, todos los datos del complemento se publican en JSON en un bróker, como mensajes retenidos (retain), bajo `<prefijo>/<PRM>/` (por defecto `linky_tic/<PRM>/`):

| Topic | Contenido |
|---|---|
| `etat` | En línea, versión, hora de publicación |
| `instantane` | Potencia, tarifa y colores en curso, registros del contador, potencia máxima del día |
| `consommation/aujourdhui`, `hier`, `semaine`, `mois`, `annee` | kWh, valle/punta, coste, potencia máxima |
| `consommation/7_jours` | Los últimos 7 días |
| `mensuel` | Balance del mes en curso frente a la cuota |
| `reseau/tempo`, `ejp`, `pp`, `ecowatt`, `carbone`, `enedis` | Señales de la red |
| `comparatif` | Tu oferta, su puesto y las 5 ofertas más baratas |
| `prix` | Tabla Tempo vigente (`BLEU`, `BLANC`, `ROUGE` × `HC`, `HP`, en €/kWh con IVA) y término fijo mensual, según la oferta elegida en **Contrat** |

Ajustes:
- **Bróker de Home Assistant (Mosquitto)**: marcado por defecto, el host, el puerto y las credenciales los proporciona el Supervisor. Desmárcalo para otro bróker (host, puerto, usuario, contraseña, TLS).
- **Prefijo**, **QoS**, **retain** y **frecuencia de publicación** (5 minutos por defecto).

Los botones **Tester la connexion** y **Publier maintenant** comprueban el envío. La tarjeta **Messages MQTT** relee el bróker y muestra los mensajes por categoría.

#### Descubrimiento de Home Assistant

Marcada por defecto, la casilla **Découverte Home Assistant** publica también los mensajes de descubrimiento MQTT: Home Assistant crea el dispositivo **«Linky TIC»**, con unas sesenta entidades (potencia y tasa de carga, colores Tempo de hoy y de mañana, registros, consumo y coste por día, semana, mes y año, factura estimada del mes, saldo de cuotas y regularización estimada, consejo de potencia contratada, días Tempo, EJP y PP restantes, EcoWatt, intensidad de carbono, estado de las API de Enedis, puesto de tu oferta y ahorro posible, TIC en línea, versión). En Tempo, los registros se nombran por color y tarifa («Index HC Bleu»…); si no, EASF01 a EASF06, desactivados por defecto. El registro de inyección (EAIT) solo aparece si el contador tiene uno.

La entidad **precio actual del kWh** (€/kWh con IVA, color y hora en curso, según tu tabla) puede elegirse en el panel de Energía como «entidad con el precio actual»: Home Assistant valora entonces también el consumo de cada aparato seguido (enchufes inteligentes…). Las configuraciones de descubrimiento solo se reenvían si cambian, y al menos una vez por hora.

El saldo y la regularización siguen el **inicio de periodo** ajustado en la pestaña **Consommation** (el día de tu factura anual).

- Las configuraciones se publican bajo `<prefijo de descubrimiento>/<componente>/linky_tic_<PRM>/<entidad>/config` (prefijo `homeassistant` por defecto), siempre como mensajes retenidos.
- Desmarcar la casilla borra esas configuraciones en la siguiente publicación: el dispositivo desaparece de Home Assistant.
- Deja **retain** marcado: si no, las entidades quedan «desconocidas» tras reiniciar Home Assistant, hasta la siguiente publicación.

Con un **bróker externo** retransmitido a Home Assistant por un puente Mosquitto (`bridge.conf`), deja entrar las dos familias de topics (la tarjeta MQTT muestra estas líneas con tu PRM):

```conf
topic linky_tic/<PRM>/# in 0
topic homeassistant/+/linky_tic_<PRM>/+/config in 0
```

### Grafana

Para conectarse directamente a la base:
1. Indica la opción `grafana_password`.
2. Abre el puerto **5432** en la sección Red.
3. En Grafana, añade una fuente de datos **PostgreSQL** con el host `<IP de Home Assistant>:5432`, la base `linky_tic`, el usuario `grafana_ro` y esa contraseña, sin SSL.

El acceso es de solo lectura, sobre todas las tablas de datos (`jour`, `conso_horaire`, `courbe_30min`, `releve`, `grille_prix`, `mensualite`, `taux_taxes`…). Está limitado a la red local.

**Panel listo para importar**: [`grafana/linky-tic.json`](grafana/linky-tic.json) (*Dashboards › New › Import*, y elige la fuente PostgreSQL). Muestra el consumo y el coste del periodo, la parte de horas valle, el consumo diario en valle/punta, los días por color y el calendario Tempo, el coste mensual, la potencia máxima diaria y la curva de carga semihoraria.

### Comparador de ofertas de JC144

La pestaña **Courbe 30 min** exporta un fichero `conso-courbe-30min_<PRM>_<inicio>-<fin>.csv` con el formato esperado por el [comparador de JC144](https://github.com/JC144/EDF_Simulateur_Prix). Solo se exportan los días completos. No cambies el nombre del fichero.

---

## Datos y copias de seguridad

- La base **PostgreSQL 17** está en `/data/postgres`. Nunca se purga, sobrevive a las actualizaciones y forma parte de las copias de seguridad de Home Assistant.
- La copia del complemento se hace **en caliente**, sin pararlo: justo antes, la base se copia con `pg_dump` (copia coherente) en `/data/sauvegarde_ha`; los ficheros de PostgreSQL, que cambian durante la copia, no se guardan. Tras una restauración, el complemento recrea la base desde esa copia al arrancar.
- **Watchdog**: el Supervisor consulta `/api/sante` (interfaz y base) y reinicia el complemento si deja de responder.
- **TIC en línea**: la pestaña **Réglages › Compteur** y la entidad MQTT «TIC en ligne» avisan de un ZLinky silencioso (ningún valor en 15 minutos, o ZLinky no disponible en Home Assistant).
- Tras una parada, las lecturas perdidas se recuperan del historial de Home Assistant, dentro de su retención (10 días por defecto). Más allá, las estadísticas horarias de los registros dan días correctos, pero no la curva semihoraria.

---

## Corregir la base

En la pestaña **Réglages › Données et sauvegardes**, tarjeta «Corriger la base». Cada corrección es puntual, queda registrada y va seguida del recálculo de los días afectados:
- **Color Tempo de un día**: se impone, tiene prioridad sobre el del contador y puede retirarse para volver al color leído.
- **Lecturas de un periodo**: muestra las lecturas de una magnitud (registro, potencia, curva, STGE…) entre dos instantes y borra las aberrantes. Los días se recalculan interpolando entre las lecturas restantes.
- **Recálculo** de un periodo elegido.

**Acceso completo**: con la opción `admin_password` y el puerto 5432, conecta **pgAdmin** o **DBeaver** a `<IP de Home Assistant>:5432`, con la base `linky_tic`, el usuario `linky_admin` y esa contraseña. El acceso es de lectura y escritura sobre todas las tablas, solo en la red local. Un error puede dañar los datos: descarga antes la base.

## Guardar la base

- **Copias de seguridad de Home Assistant**: la base ya está incluida. Home Assistant puede enviarlas a **Google Drive**, **OneDrive**, **Home Assistant Cloud** o un **NAS (Synology…) por SMB o NFS**, en *Ajustes › Sistema › Copias de seguridad*.
- **Descargar la base** (pestaña **Réglages › Données et sauvegardes**): un fichero `linky_tic_AAAAMMDD-HHMM.sql.gz` (exportación `pg_dump` en SQL comprimido), para guardar en un PC. Se puede leer y restaurar en cualquier sitio, incluso sin Home Assistant.
- **Restaurar**: deja ese fichero en la misma tarjeta. La restauración es todo o nada: si hay un error, la base queda intacta. La base actual se copia antes en `/data/sauvegardes/avant_restauration.sql.gz`.
- **Copias automáticas**: hasta 20 destinos, cada uno con su frecuencia y su número de copias (24 h y 7 copias por defecto). La base se envía a todos a la vez, y un fallo no afecta a los demás. La conexión es directa, sin ajustar nada en Home Assistant:
  - **CIFS / SMB** (Synology, OpenMediaVault, Windows…): `\\192.168.1.22\Recurso\linky_tic`, con usuario y contraseña.
  - **NFS**: `192.168.1.22:/volume1/Recurso/linky_tic`. El servidor debe autorizar la dirección IP de Home Assistant en lectura y escritura.
  - **Disco o carpeta**: un disco USB o un recurso ya montado, por ejemplo `/share/USB/linky_tic`.
  - **Envío automático por WebDAV**: a un **Synology** (paquete *WebDAV Server*, puerto HTTPS 5006), **Nextcloud** (`https://…/remote.php/dav/files/<usuario>/<carpeta>/`), ownCloud, Box o pCloud. Ajustas la frecuencia (24 h por defecto) y el número de copias guardadas (7 por defecto, las más antiguas se borran). Los botones **Tester** y **Envoyer maintenant** están en la misma tarjeta. Una casilla permite aceptar un certificado autofirmado.

---

## Limitaciones conocidas

- El registro STGE debe publicarse en hexadecimal, por ejemplo `833AD401`.
- En el ZLinky, STGE, LTARF, NGTF, SMAXSN-1, PREF y DATE no se envían espontáneamente (atributos de solo lectura). Los registros, SMAXSN, SINSTS y CCASN sí. La potencia máxima viene por tanto de SMAXSN, y un valor republicado al volver el ZLinky (tras «unavailable») no fija el color Tempo.
- Las opciones **Tempo**, **horas valle (HC/HP)** y **base** están soportadas (0.8.0). Las opciones EJP, fin de semana o estacionales del contador todavía no: elige la opción más cercana en `option_tarifaire`.
- Fuera de Tempo, la importación de los ficheros de EDF toma la curva semihoraria, con las horas valle de tu contrato (a comprobar antes de importar), pero no los registros diarios del fichero.

---

## Desarrollo

### Arquitectura

```
ZLinky ──► Zigbee2MQTT o ZHA ──► entidades HA ──► API WebSocket (estado, historial, estadísticas)
                                                         │
                   datos abiertos RTE (color de mañana) ─┤
                   catálogo linky-tic-offres ────────────┤
                                                         ▼
                              complemento Linky TIC (Python 3.12, aiohttp, asyncpg)
                              ├─ lecturas brutas ────────► PostgreSQL 17 (/data, nunca purgada)
                              ├─ cálculo: medias horas → horas → días, colores, costes, potencia máx.
                              ├─ sensor ─────────────────► POST /api/states
                              ├─ estadísticas Energía ───► recorder/import_statistics
                              ├─ exportaciones ──────────► InfluxDB, VictoriaMetrics
                              └─ interfaz (ingress 8099, directo 8100)
```

| Fichero (`linky_tic/app/linky_tic/`) | Función |
|---|---|
| `stge.py`, `tarifs.py` | Decodificación de STGE y LTARF, día Tempo, color de mañana |
| `decoupage.py`, `moteur.py` | Lecturas → medias horas, horas, días; colores, costes, potencia máxima |
| `format_carte.py` | Atributos del sensor con el formato de la tarjeta |
| `historique.py`, `ha.py` | Cliente de Home Assistant, lectura del historial y de las estadísticas |
| `source_mqtt.py` | Lectura directa del ZLinky en Zigbee2MQTT (opción `source: mqtt`), sin pasar por Home Assistant |
| `config.py`, `configuration.py` | Opciones del complemento; asistente de configuración fuera de Home Assistant OS (contenedor LXC…) |
| `service.py` | Importación, tiempo real, cálculo periódico, publicación, exportaciones, RTE |
| `rte.py` | Colores Tempo de los datos abiertos de RTE |
| `mensuel.py`, `facturation.py` | Balance mensual, cuotas, desglose de la factura, conversión sin IVA → con IVA |
| `offres.py`, `catalogue_offres.py` | Catálogo de ofertas, contribución, verificación |
| `prix.py` | Tablas de precios fechadas: precio vigente cada día |
| `import_edf.py` | Lectura del archivo de EDF y reconstrucción de los registros |
| `import_enedis.py` | Lectura de los ficheros diarios de Enedis (.xlsx, .csv) |
| `logement.py` | Etiqueta energética estimada de la vivienda (escala del DPE francés) |
| `production.py` | Producción inyectada diaria e ingresos del contrato de compra (EDF OA) |
| `mqtt_export.py` | Exportación MQTT: topics, publicación, lectura de los mensajes retenidos |
| `exports.py`, `jc144.py` | Line protocol (InfluxDB, VictoriaMetrics), CSV para JC144 |
| `signaux.py` | Tempo (temporada), EJP (EDF), EcoWatt, intensidad de carbono (éCO2mix), estado de los servicios de Enedis |
| `puissance.py` | Potencia contratada: días cercanos al límite, consejo (mantener, bajar o subir un escalón) |
| `notifications.py` | Notificaciones de Home Assistant, cada alerta enviada una sola vez |
| `comparatif.py` | Comparativa: reparto del consumo, precios por tipo de oferta, clasificación y diferencias |
| `sauvegarde.py` | Exportación (`pg_dump`), restauración (`psql`), envío WebDAV con rotación |
| `demo.py` | Modo demo: calendario Tempo y curva ficticios, cliente de Home Assistant simulado, demo en PC |
| `db.py`, `migrations/` | Base PostgreSQL y migraciones |
| `web.py`, `web/` | API JSON e interfaz (HTML, JS y CSS sin dependencias) |

### Pruebas

```powershell
cd linky_tic\app
py -3.12 -m venv ..\..\.venv
..\..\.venv\Scripts\python -m pip install -e ".[dev]"
..\..\.venv\Scripts\python -m pytest -q
```

- **Lógica cubierta**: STGE, reparto (cambios de hora incluidos), costes con tablas fechadas, formato del sensor, historial, cuotas, facturación, catálogo, exportaciones, CSV JC144, importación de EDF, introducción de precios, color de mañana, modo demo, correcciones, exportación y restauración (PostgreSQL real), envío WebDAV (servidor falso).
- **Datos reales**: los registros reales del ZLinky de noviembre y diciembre de 2026, comparados con los datos de Enedis, con menos de 0,2 kWh y 5 céntimos de diferencia por día.
- **Base real**: `test_base_postgres.py` arranca un PostgreSQL portátil (`pgserver`), o usa `LINKY_TIC_TEST_DSN`.

La CI (`.github/workflows/build.yml`) ejecuta las pruebas y después construye la imagen para amd64 y aarch64. En `main`, publica en ghcr.io las imágenes de una nueva versión de `config.yaml` (`ghcr.io/marlboro62/amd64-linky-tic` y `aarch64-linky-tic`); una versión ya publicada nunca se sobrescribe. También prueba el perfil AppArmor (`linky_tic/apparmor.txt`): la prueba de la copia en caliente se repite con el contenedor confinado, y cualquier denegación hace fallar la CI.

### Demo en línea

La demo de GitHub Pages (`demo/`) es una instantánea de la demo local: [`.github/scripts/demo_en_ligne.py`](.github/scripts/demo_en_ligne.py) recoge las peticiones hechas por la interfaz en el registro de la demo, guarda cada respuesta en `demo/donnees/` y copia la interfaz con [`demo-en-ligne.js`](.github/scripts/demo-en-ligne.js), que congela el reloj y sirve esas respuestas. Para regenerarla:

```powershell
cd linky_tic\app
$env:LINKY_TIC_DEMO_SOLAIRE = "1"   # con la producción solar ficticia
..\..\.venv\Scripts\python -m linky_tic.demo > demo.log 2>&1   # en otro terminal, dejado abierto
cd ..\..
.venv\Scripts\python .github\scripts\demo_en_ligne.py --journal linky_tic\app\demo.log --onglets
```

### Versiones

Versión estable actual: [la última publicada](https://github.com/Marlboro62/linky-tic-addon/releases/latest). El número es el mismo en `config.yaml`, `__init__.py`, `pyproject.toml` (forma PEP 440) y `CHANGELOG.md`. El detalle de cada versión, betas incluidas, está en [linky_tic/CHANGELOG.md](linky_tic/CHANGELOG.es.md).

---

## Apoyo y licencia

Los comentarios y sugerencias son bienvenidos en las [issues](https://github.com/Marlboro62/linky-tic-addon/issues). Si el complemento te resulta útil, un [café](https://www.buymeacoffee.com/Marlboro62) o un [Ko-fi](https://ko-fi.com/M4M2QL45X) siempre se agradecen.

Licencia: propietaria, todos los derechos reservados. Se permite el uso personal y no comercial; cualquier otro uso (modificación, redistribución, reutilización del código, uso comercial) requiere el permiso por escrito del autor. Detalles e historial en [LICENSE](LICENSE) (en francés). Linky TIC no está afiliado a Enedis, RTE, EDF ni LiXee.
