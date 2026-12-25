/* Démo en ligne de Linky TIC (GitHub Pages) : données fictives figées, sans serveur.
   - L'horloge est figée au moment de la capture : l'interface redemande exactement les adresses enregistrées.
   - Les appels « api/… » sont servis par les fichiers de donnees/ ; les actions d'écriture sont désactivées. */
(() => {
  const INSTANT = 1798173968129;
  const REPLIS = {"api/acces": "api_acces.json", "api/appareils/compteur": "api_appareils_compteur.json", "api/appareils/journee": "api_appareils_journee_id_sensor.demo_cumulus_energy_jour_2026-12-24.json", "api/capteur": "api_capteur.json", "api/capteurs": "api_capteurs.json", "api/comparatif": "api_comparatif.json", "api/contrat": "api_contrat.json", "api/contrat/apercu": "api_contrat_apercu_fournisseur_EDF_offre_Tempo_type_TEMPO_puissance_9.json", "api/courbe": "api_courbe_jour_2026-12-24.json", "api/etat": "api_etat.json", "api/exports": "api_exports.json", "api/jours": "api_jours_debut_2000-01-01_fin_2026-12-25.json", "api/logement": "api_logement.json", "api/mensualites": "api_mensualites.json", "api/mois": "api_mois_debut_2026-01-01.json", "api/mqtt": "api_mqtt.json", "api/notifications": "api_notifications.json", "api/notifications/services": "api_notifications_services.json", "api/offres/resume": "api_offres_resume.json", "api/offres": "api_offres_fournisseur_EDF.json", "api/prix": "api_prix.json", "api/production": "api_production.json", "api/puissance/analyse": "api_puissance_analyse.json", "api/reglages": "api_reglages.json", "api/sante": "api_sante.json", "api/sauvegardes": "api_sauvegardes.json", "api/signaux": "api_signaux.json", "api/taxes": "api_taxes.json"};
  const D = Date;
  class DateFigee extends D {
    constructor(...a) { if (a.length) super(...a); else super(INSTANT); }
    static now() { return INSTANT; }
  }
  window.Date = DateFigee;

  const cle = (c) => c.replace(/[^A-Za-z0-9._-]/g, "_").slice(0, 180) + ".json";
  const original = window.fetch.bind(window);
  const refus = (msg, statut = 403) => new Response(msg, { status: statut, headers: { "Content-Type": "text/plain; charset=utf-8" } });
  const ACTION = "Démo en ligne : cette action est désactivée (aucun serveur, données figées). Installez l'add-on ou lancez la démo sur votre PC pour l'essayer.";
  let minuterie;
  const annoncer = (msg) => {  // message visible même si l'interface n'affiche pas l'erreur
    let t = document.getElementById("demo-message");
    if (!t) {
      t = document.createElement("div");
      t.id = "demo-message";
      t.style.cssText = "position:fixed;left:50%;bottom:24px;transform:translateX(-50%);z-index:9999;max-width:90vw;"
        + "padding:12px 18px;border-radius:12px;background:#1f2b1f;color:#e8ffe8;border:1px solid #4ade80;"
        + "box-shadow:0 8px 30px rgba(0,0,0,.45);font:14px system-ui,sans-serif";
      document.body.appendChild(t);
    }
    t.textContent = msg;
    t.style.display = "block";
    clearTimeout(minuterie);
    minuterie = setTimeout(() => { t.style.display = "none"; }, 5000);
  };

  window.fetch = async (entree, opts = {}) => {
    const url = new URL(typeof entree === "string" ? entree : entree.url, location.href);
    const i = url.pathname.indexOf("/api/");
    if (i < 0 && !url.pathname.startsWith("api/")) return original(entree, opts);
    const chemin = url.pathname.slice(i + 1) + url.search;
    if ((opts.method || "GET").toUpperCase() !== "GET") {
      annoncer(ACTION);
      return refus(ACTION);
    }
    for (const nom of [cle(chemin), REPLIS[chemin.split("?")[0]]]) {
      if (!nom) continue;
      const r = await original(`donnees/${nom}`);
      if (r.ok) return r;
    }
    return refus("Démo en ligne : donnée non enregistrée dans l'instantané.", 404);
  };

  document.addEventListener("DOMContentLoaded", () => {
    const b = document.createElement("div");
    b.className = "bandeau-demo";
    // Heure de Paris quel que soit le fuseau du visiteur (toute la page est figée sur l'heure française)
    const quand = new D(INSTANT).toLocaleString("fr-FR", { dateStyle: "long", timeStyle: "short", timeZone: "Europe/Paris" })
      .replace(/(\d+):(\d+)/, "$1 h $2");
    b.innerHTML = `🌐 <b>Démo en ligne</b> : données fictives (PRM 00000000000000), instantané figé au ${quand}, `
      + `actions désactivées. <a href="https://github.com/Marlboro62/linky-tic-addon" style="color:inherit;text-decoration:underline">Installer l'add-on</a>`;
    document.body.prepend(b);
    // Un seul bandeau : celui du mode démo de l'add-on (« rien n'est lu ni écrit dans Home Assistant ») ne concerne pas la démo en ligne
    const st = document.createElement("style");
    st.textContent = "#bandeau-demo { display: none !important; }";
    document.head.append(st);
  });
})();
