"use strict";
// Linky TIC — interface (ingress). Adresses relatives : l'ingress ajoute son propre préfixe.

const COUL = ["BLEU", "BLANC", "ROUGE"];
const LIB = { BLEU: "Bleu", BLANC: "Blanc", ROUGE: "Rouge" };
const VAR = (c, t) => `var(--${c.toLowerCase()}-${t.toLowerCase()})`;
const $ = (s) => document.querySelector(s);
const nf = (n, d = 1) => (n === null || n === undefined || Number.isNaN(n) ? "—" : Number(n).toLocaleString("fr-FR", { minimumFractionDigits: d, maximumFractionDigits: d }));
const eur = (n) => (n === null || n === undefined ? "—" : Number(n).toLocaleString("fr-FR", { style: "currency", currency: "EUR" }));
const iso = (d) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
const jourFr = (s, opt = { weekday: "short", day: "2-digit", month: "2-digit" }) => new Date(s + "T12:00:00").toLocaleDateString("fr-FR", opt);
const heureFr = (s) => (s ? new Date(s).toLocaleTimeString("fr-FR", { hour: "2-digit", minute: "2-digit" }) : "—");
const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

async function api(chemin, opts) {
  const r = await fetch(chemin, opts);
  if (r.status === 401) location.reload();  // session expirée : page de connexion
  if (!r.ok) throw new Error((await r.text()) || r.statusText);
  return r.json();
}

/* ------------------------------------------------------------ bulle */
const bulle = $("#bulle");
function montrer(ev, html) {
  bulle.innerHTML = html;
  bulle.style.display = "block";
  const x = Math.min(ev.clientX + 14, window.innerWidth - bulle.offsetWidth - 8);
  bulle.style.left = x + "px";
  bulle.style.top = ev.clientY + 14 + "px";
}
document.addEventListener("mousemove", (ev) => { if (!ev.target.closest("[data-bulle]")) bulle.style.display = "none"; });
function brancherBulles(el, textes) {
  el.querySelectorAll("[data-bulle]").forEach((n) => n.addEventListener("mousemove", (ev) => montrer(ev, textes[n.dataset.bulle])));
}

/* ------------------------------------------------------------ graphes SVG */
function barresEmpilees(el, jours, { hauteur, fin = false, bulle: suite, texte, etiquette, moyenne } = {}) {  // fin : petites valeurs (un appareil), axe à sa mesure
  const W = el.clientWidth || 800, H = hauteur || el.clientHeight || 260, g = fin ? 42 : 34, b = 28;
  const plusHaut = Math.max(0, ...jours.map((j) => j.total_kwh || 0)), max = fin ? arrondiMax(Math.max(plusHaut, 1e-3)) : Math.max(1, plusHaut);
  const pas = (W - g - 6) / Math.max(1, jours.length), lb = Math.min(fin ? 70 : Infinity, Math.max(2, pas * 0.72));
  const haut = 24;  // place de l'étiquette de moyenne, au-dessus des barres
  const ech = (v) => (v / max) * (H - b - haut);
  const pid = `${el.id || "g"}-h-`, aujourdhui = iso(new Date());
  // Heures creuses rayées : même teinte que les heures pleines, rayures plus foncées
  let s = `<defs>${COUL.map((c) => `<pattern id="${pid}${c}" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="6" height="6" fill="${VAR(c, "HP")}"/><rect width="3" height="6" fill="${VAR(c, "HC")}"/></pattern>`).join("")}</defs>`;
  for (let k = 0; k <= 4; k++) {
    const v = (max * k) / 4, y = H - b - ech(v);
    s += `<line x1="${g}" x2="${W}" y1="${y}" y2="${y}" stroke="var(--bord)"/><text x="${g - 4}" y="${y + 4}" text-anchor="end">${nf(v, !fin || max >= 40 ? 0 : max < 0.4 ? 3 : max < 4 ? 2 : 1)}</text>`;
  }
  const textes = {}, pasDates = Math.max(1, Math.ceil(38 / pas));  // autant de dates que la largeur le permet, la dernière toujours
  jours.forEach((j, i) => {
    const x = g + i * pas + (pas - lb) / 2, auj = j.jour === aujourdhui;
    let y = H - b;
    const d = j.detail || {};
    for (const c of COUL) for (const t of ["HC", "HP"]) {
      const v = d[c]?.[t] || 0;
      if (v <= 0) continue;
      const h = ech(v);
      y -= h;
      s += `<rect x="${x}" y="${y}" width="${lb}" height="${h}" fill="${t === "HC" ? `url(#${pid}${c})` : VAR(c, t)}" rx="1.5" data-bulle="${i}"/>`;
    }
    // Total sans répartition HC/HP (importé de MyElectricalData) : barre neutre
    if (j.total_kwh && j.hc_kwh === null) { y -= ech(j.total_kwh); s += `<rect x="${x}" y="${y}" width="${lb}" height="${ech(j.total_kwh)}" fill="var(--doux)" rx="1.5" data-bulle="${i}"/>`; }
    if (!j.total_kwh) s += `<rect x="${x}" y="${H - b - 2}" width="${lb}" height="2" fill="var(--bord)"/>`;
    // Jour en cours entouré ; liseré de la couleur Tempo du jour sous la barre
    if (auj && j.total_kwh) s += `<rect x="${x - 2}" y="${y - 2}" width="${lb + 4}" height="${H - b - y + 4}" rx="3" fill="none" stroke="var(--accent)" stroke-width="2" pointer-events="none"/>`;
    if (j.couleur && !horsTempo()) s += `<rect x="${x}" y="${H - b + 4}" width="${lb}" height="4" rx="2" fill="${VAR(j.couleur, "HP")}"/>`;
    const colle = fin && i < jours.length - 1 && x + lb / 2 > W - 58;  // chevaucherait la dernière date, calée à droite
    if ((fin || jours.length <= 40) && (jours.length - 1 - i) % pasDates === 0 && !colle) s += `<text x="${x + lb / 2 + 17 > W ? W : x + lb / 2}" y="${H - 5}" text-anchor="${x + lb / 2 + 17 > W ? "end" : "middle"}"${auj ? ' style="fill:var(--accent);font-weight:700"' : ""}>${etiquette ? etiquette(j) : jourFr(j.jour, { day: "2-digit", month: "2-digit" })}</text>`;
    textes[i] = texte ? texte(i) : `<b>${jourFr(j.jour, { weekday: "long", day: "numeric", month: "long" })}</b>${j.couleur ? ` · <span class="t-${j.couleur.toLowerCase()}">${LIB[j.couleur]}</span>` : ""}<br>`
      + `Total ${nf(j.total_kwh, 2)} kWh${ETAT?.option === "BASE" ? "" : ` · HC ${nf(j.hc_kwh, 2)} · HP ${nf(j.hp_kwh, 2)}`}${suite ? suite(j) : `<br>Coût ${eur(j.cout)}`}`
      + (j.complet ? "" : "<br><i>journée incomplète</i>");
  });
  // Ligne de moyenne (journées complètes)
  const pleins = jours.filter((j) => j.complet && j.total_kwh > 0);
  if (pleins.length >= 5) {
    const moy = pleins.reduce((n, j) => n + j.total_kwh, 0) / pleins.length, ym = H - b - ech(moy);
    s += `<line x1="${g}" x2="${W}" y1="${ym}" y2="${ym}" stroke="var(--alerte)" stroke-width="1.5" stroke-dasharray="5 4" pointer-events="none"/>`
      + `<rect x="${W - 124}" y="1" width="120" height="18" rx="9" fill="var(--carte)" stroke="var(--alerte)" pointer-events="none"/>`
      + `<text x="${W - 64}" y="14" text-anchor="middle" pointer-events="none" style="fill:var(--alerte);font-weight:600">moyenne ${moyenne ? moyenne(moy) : `${nf(moy, fin && moy < 1 ? 2 : 1)} kWh`}</text>`;
  }
  el.innerHTML = `<svg viewBox="0 0 ${W} ${H}" preserveAspectRatio="none">${s}</svg>`;
  brancherBulles(el, textes);
}

/* ------------------------------------------------------------ en-tête */
let ETAT = null;
// Option du compteur → type d'offre du catalogue ; hors Tempo, libellé d'une « série » (couleur, tarif) interne
const TYPE_OPTION = { TEMPO: "TEMPO", HC: "HC_HP", BASE: "BASE" };
const horsTempo = () => ETAT && ETAT.option && ETAT.option !== "TEMPO";
const serie = (c, t) => (!horsTempo() ? `${LIB[c]} ${t}` : ETAT.option === "BASE" ? "Base" : t);
// Séries affichées : six en Tempo, HC et HP (couleur interne BLEU) en heures creuses, une seule en base
const COUL_AFF = () => (horsTempo() ? ["BLEU"] : COUL);
const TARIFS_AFF = () => (horsTempo() && ETAT.option === "BASE" ? ["HP"] : ["HC", "HP"]);
const SERIES_AFF = () => COUL_AFF().flatMap((c) => TARIFS_AFF().map((t) => [c, t]));
const libOption = () => ({ TEMPO: "Tempo", HC: "heures creuses", BASE: "base" })[ETAT?.option || "TEMPO"];
async function chargerEtat() {
  ETAT = await api("api/etat");
  $("#bandeau-demo").hidden = !ETAT.mode_demo;
  document.body.classList.toggle("lecture-seule", !!ETAT.lecture_seule);  // masque les éléments « admin »
  $("#p-lecture").hidden = !ETAT.lecture_seule;
  montrerPage("configuration", ETAT.autonome && !ETAT.mode_demo);
  montrerPage("appareils", !!ETAT.page_appareils);
  if (ETAT.eait != null) montrerProduction(true);
  if (ETAT.autonome && ETAT.configure === false && !ETAT.mode_demo && !document.getElementById("config").classList.contains("actif")) ouvrir("config");
  // Légendes des graphiques et titres : sans couleur hors Tempo
  document.querySelectorAll(".legende i[class^='c-']").forEach((i) => {
    const [, c, t] = i.className.split("-"), sp = i.parentElement;
    if (!sp.dataset.lib) sp.dataset.lib = sp.textContent;
    sp.hidden = horsTempo() && (c !== "bleu" || (ETAT.option === "BASE" && t === "hc"));
    sp.lastChild.textContent = horsTempo() ? serie(c.toUpperCase(), t.toUpperCase()) : sp.dataset.lib;
  });
  $("#titre-repartition").textContent = horsTempo() ? "Répartition HC/HP" : "Répartition HC/HP et par couleur Tempo";
  // Corrections : index nommés selon l'option du compteur (EASF01 Base, EASF01 HC / EASF02 HP…)
  const LIB_TEMPO = { easf01: "Bleu HC", easf02: "Bleu HP", easf03: "Blanc HC", easf04: "Blanc HP", easf05: "Rouge HC", easf06: "Rouge HP" };
  const LIB_OPT = { BASE: { easf01: "Base" }, HC: { easf01: "HC", easf02: "HP" } }[ETAT.option] || LIB_TEMPO;
  document.querySelectorAll("select[name=grandeur] option[value^=easf]").forEach((o) => {
    o.textContent = `${o.value.toUpperCase()} ${LIB_OPT[o.value] || "(non utilisé)"}`;
  });
  $("#titre-repartition").parentElement.hidden = ETAT.option === "BASE";  // une seule série : rien à répartir
  entete();
  bandeauAccueil();
}
// En-tête : TIC en ligne, capsule Tempo, tarif en cours, charge de la puissance, liseré à la couleur du jour
// De minuit à 6 h, le jour Tempo de la veille continue : « aujourd'hui » et « demain » seraient trompeurs
const nuitTempo = () => !horsTempo() && new Date().getHours() < 6;
const jourCourt = (dans = 0) => { const d = new Date(); d.setDate(d.getDate() + dans); return jourFr(iso(d), { weekday: "short", day: "numeric" }); };
// RTE publie la couleur du lendemain vers 10 h 30
const pasAnnonce = () => (new Date().getHours() * 60 + new Date().getMinutes() < 630 ? "annoncé vers 10 h 30" : "pas encore annoncé");
const icone = (n) => `<svg class="ic" aria-hidden="true"><use href="#i-${n}"/></svg>`;
// Rien reçu à cause d'un réglage : le dire, plutôt que d'accuser le ZLinky
const PROBLEME_TIC = {
  entites: ["aucune entité trouvée", "Home Assistant n'a aucune des entités du ZLinky indiquées dans la configuration : vérifiez leurs noms.", "vérifiez leurs noms dans la configuration"],
  topic: ["aucune valeur reçue", "Zigbee2MQTT n'a rien publié sur le topic indiqué dans la configuration : vérifiez le nom du ZLinky, majuscules comprises.", "vérifiez le topic dans la configuration"],
};
// Tarif en cours en clair : le compteur envoie des codes (« TH.. », « HP.. », « HCJB »), surtout en mode historique
const TARIFS = { TH: { long: "Toutes les heures", court: "Base", detail: "option Base, même prix toute la journée" }, HC: { long: "Heures creuses", court: "HC" }, HP: { long: "Heures pleines", court: "HP" },
  HN: { long: "Heures normales", court: "HN", detail: "heures normales (EJP)" }, PM: { long: "Pointe mobile", court: "Pointe", detail: "pointe mobile (EJP)" } };
function libelleTarif() {
  const b = (ETAT.ltarf || "").trim().toUpperCase();
  if (!b) return null;
  if (ETAT.tarif_en_cours && !horsTempo()) return TARIFS[ETAT.tarif_en_cours.tarif];
  if (/^TH\b|^BASE$|TOUTES? (LES )?HEURES/.test(b)) return TARIFS.TH;
  if (/^HN\b|NORMALE/.test(b)) return TARIFS.HN;
  if (/^PM\b|POINTE MOBILE/.test(b)) return TARIFS.PM;
  return /\bHC\b|CREUSE/.test(b) ? TARIFS.HC : /\bHP\b|PLEINE/.test(b) ? TARIFS.HP : null;
}
function entete() {
  const T = !horsTempo(), jour = T ? ETAT.couleur_jour : null, demain = T ? ETAT.couleur_demain : null, rte = ETAT.couleur_demain_source === "rte";
  const tic = $("#p-tic");
  tic.hidden = ETAT.tic_en_ligne === undefined;
  tic.classList.toggle("ko", !ETAT.tic_en_ligne);
  tic.lastElementChild.textContent = ETAT.tic_en_ligne ? "En ligne" : ETAT.tic_probleme ? "À configurer" : "Hors ligne";
  tic.title = "TIC du compteur. " + (ETAT.tic_probleme ? PROBLEME_TIC[ETAT.tic_probleme][1] : ETAT.tic_derniere ? `Dernière valeur reçue le ${new Date(ETAT.tic_derniere).toLocaleString("fr-FR")}.` : "");
  const c = (lib, x) => `<i class="puce ${x || "AUCUNE"}"></i>${lib} <b>${x ? LIB[x] : '<span class="long">non annoncé</span><span class="court">à venir</span>'}</b>`;
  $("#p-tempo").hidden = !T;
  $("#p-tempo").className = `capsule ${jour || ""}`;
  $("#p-jour").innerHTML = c(nuitTempo() ? "Jusqu'à 6 h" : "Aujourd'hui", jour);
  $("#p-demain").innerHTML = c(nuitTempo() ? cap(jourCourt()) : "Demain", demain);
  $("#p-demain").title = !demain ? "Pas encore annoncée : RTE la publie vers 10 h 40, le compteur la reçoit vers 20 h."
    : rte ? "Couleur annoncée par RTE ; le compteur la recevra d'Enedis vers 20 h." : "Couleur reçue par le compteur.";
  document.documentElement.style.setProperty("--lisere", jour ? `var(--${jour.toLowerCase()}-hp)` : "var(--accent)");
  // Rouge annoncé par un signal PP, avant la couleur officielle de RTE (publiée la veille)
  const ra = ETAT.rouge_annonce, pr = $("#p-rouge");
  pr.hidden = !ra;
  if (ra) {
    pr.textContent = `${ra.dans === 1 ? "Demain" : cap(jourFr(ra.jour, { weekday: "short", day: "numeric" }))} : rouge annoncé`;
    pr.title = "RTE a signalé ce jour comme jour de pointe (PP), donc jour rouge Tempo. La couleur officielle est publiée la veille.";
  }
  const brut = (ETAT.ltarf || "").trim(), tarif = libelleTarif(), creuse = tarif?.court === "HC";
  $("#p-tarif").innerHTML = !brut ? "—" : icone(ETAT.option === "BASE" ? "eclair" : creuse ? "lune" : "soleil")
    + (tarif ? `<span class="long">${tarif.long}</span><span class="court">${tarif.court}</span>` : `<span>${esc(brut)}</span>`);
  $("#p-tarif").classList.toggle("serre", T);  // à côté de la capsule Tempo, la place manque sur un écran étroit
  $("#p-tarif").title = `Tarif en cours${tarif ? ` : ${tarif.detail || tarif.long.toLowerCase()}` : ""}`;
  const va = ETAT.sinsts_va, kva = ETAT.puissance_souscrite_kva, part = va != null && kva ? (va / (kva * 1000)) * 100 : null, jauge = $("#p-sinsts");
  $("#p-va").textContent = `${nf(va, 0)} VA`;
  // Version : verte à jour, orange une version de retard, rouge à partir de deux ; neutre tant que GitHub n'a pas répondu
  const bulle = $("#m-version");
  bulle.dataset.retard = ETAT.maj ? Math.min(ETAT.maj.retard, 2) : "";
  bulle.title = `Version ${ETAT.version} : ${texteMaj(ETAT.maj)}`;
  bulle.setAttribute("aria-label", bulle.title);
  firmwareUI();
  jauge.title = part === null ? "Puissance instantanée" : `${nf(part, 0)} % de la puissance souscrite (${nf(kva, Number.isInteger(kva) ? 0 : 1)} kVA)`;
  jauge.style.setProperty("--p", `${Math.min(100, part || 0)}%`);
  const fige = texteFigee();
  jauge.classList.toggle("figee", !!fige);
  if (fige) jauge.title = fige;
  jauge.style.setProperty("--c", part < 60 ? "var(--accent)" : part < 85 ? "var(--alerte)" : "var(--erreur)");
}
// Puissance qui ne bouge plus alors que les index avancent : les rapports Zigbee du ZLinky sont perdus
const texteFigee = () => ETAT?.puissance_figee ? `Puissance figée depuis le ${new Date(ETAT.puissance_figee).toLocaleString("fr-FR", { day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit" })} : reconfigurez le ZLinky dans Zigbee2MQTT ou ZHA` : "";
// Firmware du ZLinky : pastille, et fenêtre une seule fois par nouvelle version (elle se rouvre en cliquant la pastille)
function firmwareUI() {
  const f = ETAT.firmware, b = $("#m-firmware");
  b.hidden = !f;
  if (!f) return;
  b.querySelector("b").textContent = `ZLinky v${f.installe}`;
  b.dataset.retard = f.derniere ? Math.min(f.retard, 2) : "";
  b.title = `Firmware du ZLinky : v${f.installe}, ${texteFirmware(f)}`;
  b.setAttribute("aria-label", b.title);
  if (f.retard && !f.alerte && !ETAT.lecture_seule && localStorage.getItem("lt-firmware-vu") !== String(f.derniere)) fenetreFirmware();
}
const texteFirmware = (f) => (!f.derniere ? "dernière version publiée inconnue" : f.retard ? `la v${f.derniere} est disponible` : "à jour");
function fenetreFirmware() {
  const f = ETAT?.firmware, d = $("#fw-fenetre");
  if (!f || d.open) return;
  $("#fw-titre").textContent = f.retard ? "Mise à jour du ZLinky disponible" : "Firmware du ZLinky";
  $("#fw-texte").innerHTML = `Version installée : <b>v${f.installe}</b>${f.derniere ? `<br>Dernière version de LiXee : <b>v${f.derniere}</b>` : ""}`;
  $("#fw-aide").textContent = f.retard
    ? "Lisez d'abord les nouveautés. La mise à jour se lance dans Zigbee2MQTT (onglet OTA) ou dans Home Assistant avec ZHA : Linky TIC ne modifie jamais votre ZLinky. Pendant la mise à jour, les relevés peuvent s'interrompre."
    : f.derniere ? "Votre ZLinky est à jour." : "Les versions publiées par LiXee n'ont pas pu être lues.";
  $("#fw-alerte").hidden = !f.alerte;
  if (f.alerte) $("#fw-alerte").innerHTML = `⚠️ <b>Défaut signalé en v${f.derniere || f.installe}</b> : en heures creuses ou en Tempo, les valeurs du ZLinky peuvent se figer. ${f.retard ? "Mieux vaut attendre un correctif de LiXee." : "Si cela vous arrive, suivez le signalement."} <a href="${f.alerte}" target="_blank" rel="noopener">Voir le signalement</a>`;
  $("#fw-lien").href = f.page;
  d.showModal();
  if (f.retard) localStorage.setItem("lt-firmware-vu", f.derniere);
}
$("#m-firmware").onclick = fenetreFirmware;
$("#fw-fermer").onclick = () => $("#fw-fenetre").close();
const texteMaj = (m) => (!m ? "dernière version publiée inconnue" : m.retard ? `${m.retard} version${m.retard > 1 ? "s" : ""} de retard, la ${m.derniere} est disponible` : "à jour");
const texteDoublon = (v) => `Un autre Linky TIC (version ${v}) publie aussi ce compteur par MQTT : arrêtez l'un des deux`;
// Points d'alerte du menu : rouge sur Tempo et réseau (EcoWatt, jour PP, demain rouge, panne Enedis), jaune sur Réglages (TIC, sauvegardes, exports)
async function alertes() {
  const auj = iso(new Date()), dem = iso(new Date(Date.now() + 864e5)), R = [], E = [], S = [], X = [];
  const s = (await api("api/signaux").catch(() => ({}))).sources || {}, quand = (j) => (j === auj ? "aujourd'hui" : "demain");
  for (const j of s.ecowatt?.donnees?.jours || []) if ((j.jour === auj || j.jour === dem) && j.niveau >= 2) R.push(`EcoWatt ${j.niveau >= 3 ? "rouge" : "orange"} ${quand(j.jour)}`);
  for (const j of s.pp?.donnees?.jours || []) if ((j.jour === auj || j.jour === dem) && j.statut === "pp") R.push(`Jour de pointe (PP) ${quand(j.jour)}`);
  if (!horsTempo() && ETAT?.couleur_demain === "ROUGE") R.push(nuitTempo() ? "À partir de 6 h : jour rouge" : "Demain : jour rouge");
  if (ETAT?.rouge_annonce) R.push(`Jour rouge annoncé ${jourFr(ETAT.rouge_annonce.jour, { weekday: "long", day: "numeric", month: "long" })}`);
  if ((s.enedis?.donnees?.services || []).some((x) => x.statut === "down")) R.push("Un service Enedis est en panne");
  if (ETAT && !ETAT.lecture_seule) {
    if (ETAT.tic_en_ligne === false) E.push(ETAT.tic_probleme ? `ZLinky : ${PROBLEME_TIC[ETAT.tic_probleme][0]}` : "TIC hors ligne");
    if (texteFigee()) E.push("Puissance instantanée figée");
    for (const d of (await api("api/sauvegardes").catch(() => ({}))).destinations || []) if (d.erreur) S.push(`Sauvegarde en échec : ${d.nom || d.type}`);
    for (const [t, c] of Object.entries(await api("api/exports").catch(() => ({})))) if (c?.probleme) X.push(`Export ${EXPORTS[t]} : ${c.probleme}`);
    const mq = await api("api/mqtt").catch(() => ({}));
    if (mq.actif && mq.doublon) X.push(texteDoublon(mq.doublon));
    if (mq.actif && mq.erreur) X.push(`Export MQTT en échec : ${mq.erreur}`);
  }
  // Démo : les pastilles sont montrées même sans alerte
  if (ETAT?.mode_demo) { if (!R.length) R.push("Exemple d'alerte (mode démo)"); if (!E.length) E.push("Exemple d'alerte (mode démo)"); }
  ALERTES = { tempo: [R, "rouge"], compteur: [E, "jaune"], donnees: [S, "jaune"], exports: [X, "jaune"] };
  pointsAlerte();
}
// Bandeau d'accueil et anneau de puissance
function bandeauAccueil() {
  const h = new Date().getHours(), salut = h < 6 || h >= 18 ? "Bonsoir" : "Bonjour", T = !horsTempo(), t = [];
  const jour = T && ETAT.couleur_jour, demain = T && ETAT.couleur_demain, tarif = (ETAT.ltarf || "").toUpperCase();
  $("#ba-titre").innerHTML = !jour ? salut : nuitTempo() ? `${salut}, jour <span class="t-${jour.toLowerCase()}">${LIB[jour].toLowerCase()}</span> jusqu'à 6 h` : `${salut}, aujourd'hui est un jour <span class="t-${jour.toLowerCase()}">${LIB[jour].toLowerCase()}</span>`;
  if (ETAT.option !== "BASE" && /\bHC\b|CREUSE/.test(tarif)) t.push("Vous êtes en heures creuses.");
  else if (ETAT.option !== "BASE" && /\bHP\b|PLEINE/.test(tarif)) t.push("Vous êtes en heures pleines.");
  if (demain) t.push(`${nuitTempo() ? "À partir de 6 h" : "Demain"} : jour ${LIB[demain].toLowerCase()}.`);
  const ra = T && ETAT.rouge_annonce;
  if (ra) t.push(`${ra.dans === 1 ? "Demain" : cap(jourFr(ra.jour, { weekday: "long", day: "numeric", month: "long" }))} : jour rouge annoncé par RTE.`);
  if (demain === "ROUGE" || ra?.dans === 1) t.push("Gardez les gros appareils pour les heures creuses.");
  $("#ba-texte").textContent = t.join(" ") || "Voici votre consommation en direct.";
  $("#ba-fete").textContent = ETAT.fete || "";
  $("#ba-fete").hidden = !ETAT.fete;
  const va = ETAT.sinsts_va, kva = ETAT.puissance_souscrite_kva, part = va != null && kva ? (va / (kva * 1000)) * 100 : null;
  $("#an-val").textContent = nf(va, 0);
  $("#an-txt").textContent = part === null ? "—" : `${nf(part, 0)} % de vos ${nf(kva, Number.isInteger(kva) ? 0 : 1)} kVA`;
  if (texteFigee()) $("#an-txt").textContent = `⚠️ ${texteFigee()}`;
  $("#anneau").style.setProperty("--p", Math.min(100, part || 0));
  $("#anneau").style.setProperty("--c", part < 60 ? "var(--accent)" : part < 85 ? "var(--alerte)" : "var(--erreur)");
}

/* ------------------------------------------------------------ tableau de bord */
/* Mini-courbe de tendance (tuiles du tableau de bord) */
function spark(vals, couleur) {
  const v = vals.filter((x) => x !== null && x !== undefined && !Number.isNaN(x));
  if (v.length < 3) return "";
  const mx = Math.max(...v), mn = Math.min(...v), W = 100, H = 26, r = mx - mn || 1;
  const pts = v.map((x, i) => `${((i * W) / (v.length - 1)).toFixed(1)},${(H - 3 - ((x - mn) / r) * (H - 6)).toFixed(1)}`).join(" ");
  return `<svg class="spark" viewBox="0 0 ${W} ${H}" preserveAspectRatio="none" aria-hidden="true"><polyline points="${pts}" fill="none" stroke="${couleur}" stroke-width="2" stroke-linejoin="round" vector-effect="non-scaling-stroke"/></svg>`;
}

async function accueil() {
  const [capteur, jours] = await Promise.all([api("api/capteur"), api(`api/jours?direct=1&debut=${iso(new Date(Date.now() - 30 * 864e5))}`)]);
  const a = capteur.attributs, P = capteur.periodes;  // a : jusqu'à la veille (carte) ; P : calendrier, aujourd'hui compris
  const pts = (...l) => l.filter(Boolean).join(" · ");
  const evo = (v, txt) => (v ? `<span class="${v > 0 ? "hausse" : "baisse"}">${v > 0 ? "+" : ""}${nf(v, 1)} %</span> ${txt}` : "");
  // Hier au calendrier, même incomplet ; sans aucune mesure hier, le dernier jour complet, annoncé comme tel
  const veille = new Date(); veille.setDate(veille.getDate() - 1);
  const mesure = jours.find((j) => j.jour === iso(veille) && j.total_kwh !== null);
  const hier = mesure || jours.filter((j) => j.complet && j.jour < iso(new Date())).slice(-1)[0];
  const nomHier = mesure || !hier ? "Hier" : "Dernier jour complet";
  const tuile = (ic, l, v, u, s, sp) => `<div class="tuile"><div class="l" data-ic="${ic}">${l}</div><div class="v">${v}<small>${u}</small></div><div class="s">${s || ""}</div>${sp || ""}</div>`;
  const pleins = jours.filter((j) => j.complet).map((j) => j.total_kwh), sp = (n) => spark(pleins.slice(-n), "var(--accent)");
  // Journée en cours, recalculée à la demande (au plus une fois par minute)
  const auj = jours.find((j) => j.jour === iso(new Date()));
  const tc = ETAT?.tarif_en_cours, B = ETAT?.option === "BASE";
  const enCours = tc ? `en cours : ${horsTempo() ? tc.tarif : `<span class="t-${tc.couleur.toLowerCase()}">${tc.tarif} ${LIB[tc.couleur]}</span>`}` : "";
  $("#tuiles").innerHTML = [
    tuile("⚡", "Aujourd'hui · " + jourFr(iso(new Date()), { weekday: "long" }), nf(auj?.total_kwh, 2), "kWh",
      pts(eur(auj?.cout), auj?.maj ? `à ${heureFr(auj.maj)}` : "")),
    B ? "" : tuile("🌗", "HC / HP aujourd'hui", `${nf(auj?.hc_kwh, 1)} / ${nf(auj?.hp_kwh, 1)}`, "kWh",
      pts(auj?.couleur && !horsTempo() ? `Jour <span class="t-${auj.couleur.toLowerCase()}">${LIB[auj.couleur]}</span>` : "", enCours)),
    tuile("📅", hier ? `${nomHier} · ${jourFr(hier.jour, { weekday: "long" })}` : "Hier", nf(hier?.total_kwh, 2), "kWh",
      pts(eur(hier?.cout), hier?.complet === false ? "⚠️ journée incomplète" : hier?.jour === a.yesterdayDate ? evo(a.yesterday_evolution, "vs la veille") : ""), sp(14)),
    ETAT?.option === "BASE" ? "" : tuile("🌗", "HC / HP hier", `${nf(hier?.hc_kwh, 1)} / ${nf(hier?.hp_kwh, 1)}`, "kWh", hier?.couleur ? `Jour <span class="t-${hier.couleur.toLowerCase()}">${LIB[hier.couleur]}</span>` : ""),
    tuile("📆", "Semaine en cours", nf(P.semaine_kwh, 1), "kWh", `${nf(P.semaine_derniere_kwh, 1)} kWh la semaine dernière`, sp(7)),
    tuile("🗓️", "Mois en cours", nf(P.mois_kwh, 1), "kWh", pts(eur(P.mois_cout), evo(P.mois_evolution, "sur un an")), sp(30)),
    tuile("⏪", "Mois dernier", nf(P.mois_dernier_kwh, 0), "kWh", evo(P.mois_dernier_evolution, "sur un an")),
    tuile("📈", `Année ${P.annee}`, nf(P.annee_kwh, 0), "kWh", ETAT?.option === "BASE" ? "" : `Part HP : ${P.annee_part_hp === null ? "—" : nf(P.annee_part_hp, 1) + " %"}`),
    tuile("🔌", "Puissance max hier", hier?.pmax_va ? nf(hier.pmax_va / 1000, 2) : "—", "kVA", hier?.pmax_va && hier.pmax_heure ? `à ${heureFr(hier.pmax_heure)}` : ""),
  ].join("");
  $("#tuiles").style.setProperty("--colonnes", B ? 4 : 5);
  barresEmpilees($("#graphe-accueil"), jours);
  saisonTempo(jours).catch((e) => console.error(e));  // à part : les données du réseau peuvent se faire attendre
}
// Carte « Ma saison Tempo » (mêmes données que l'onglet Réseau)
// Couleurs publiées, rouges annoncés et couleurs encore possibles des prochains jours
function rougesAPlacer(p) {
  if (!p) return "";
  const n = p.manque, d = (j) => jourFr(j, { day: "numeric", month: "long" });
  if (!n) return `<p class="av-rouges">🔴 Plus de rouge possible jusqu'au <b>${d(p.jusquau)}</b> : le maximum de ${p.maxi} est atteint.</p>`;
  const jours = p.jours.length ? ` : ${p.jours.map(d).join(", ").replace(/, ([^,]*)$/, " ou $1")}` : "";
  return `<p class="av-rouges">🔴 Encore ${p.mini === p.maxi ? "" : "au moins "}<b>${n} rouge${n > 1 ? "s" : ""}</b> à placer d'ici le <b>${d(p.jusquau)}</b>, parmi ${p.nombre_jours} jour${p.nombre_jours > 1 ? "s" : ""} possible${p.nombre_jours > 1 ? "s" : ""}${jours}.</p>`;
}
function joursAVenir(l, placer) {
  const txt = (j) => (j.couleur ? `jour ${LIB[j.couleur].toLowerCase()} (publié par RTE)` : j.rouge_annonce ? "rouge annoncé (signal PP)"
    : j.rouge_attendu ? "rouge attendu (minimum de rouges à atteindre d'ici la fin du mois)" : j.possibles.length === 1 ? "bleu certain" : `${j.possibles.map((c) => LIB[c].toLowerCase()).join(", ").replace(/, ([^,]*)$/, " ou $1")} possible`);
  return `${rougesAPlacer(placer)}<div class="av-jours">${l.map((j) => `<div class="av-jour ${j.couleur || j.rouge_annonce ? "sur" : ""}" title="${cap(jourFr(j.jour, { weekday: "long", day: "numeric", month: "long" }))} : ${txt(j)}">
    <small>${jourFr(j.jour, { weekday: "short" })}</small><b>${jourFr(j.jour, { day: "numeric" })}</b>
    <span class="av-c">${j.possibles.map((c) => `<i class="${c}"></i>`).join("")}</span><em>${j.couleur ? LIB[j.couleur] : j.rouge_annonce ? "Annoncé" : j.rouge_attendu ? "Attendu" : j.possibles.length === 1 ? "Certain" : "Possible"}</em></div>`).join("")}</div>
    <p class="note">Plein : couleur publiée par RTE ou rouge annoncé par un signal PP. Clair : couleurs encore possibles d'après le calendrier (dimanche toujours bleu, pas de rouge le week-end, les jours fériés, les 24 et 31 décembre), les jours déjà tirés et le nombre de rouges prévu à chaque fin de mois. Seule la couleur publiée par RTE fait foi.</p>`;
}
async function saisonTempo(jours) {
  const box = $("#saison-tempo"), avant = box.hidden;
  const sig = horsTempo() ? {} : await api("api/signaux"), T = sig.sources?.tempo?.donnees;
  box.hidden = !T?.utilises || !T?.restants;
  if (!box.hidden) {
    box.innerHTML = `<h2>Ma saison Tempo</h2><div class="note">Saison ${esc(T.saison)}</div>` + COUL.map((c) => {
      const u = T.utilises[c] || 0, rest = T.restants[c] || 0, total = u + rest;
      return `<div class="rs-ligne"><span class="t-${c.toLowerCase()}"><b>${LIB[c]}</b></span><span>${u} utilisé${u > 1 ? "s" : ""} · <b>${rest} restant${rest > 1 ? "s" : ""}</b> sur ${total}</span></div>`
        + `<div class="rs-barre"><i style="width:${(100 * u) / Math.max(1, total)}%;background:var(--${c.toLowerCase()}-hp)"></i></div>`;
    }).join("") + (sig.a_venir?.length ? `<h3 class="sous-titre">7 prochains jours</h3>${joursAVenir(sig.a_venir.slice(0, 7), sig.rouges_a_placer)}` : "");
  }
  if (box.hidden !== avant) barresEmpilees($("#graphe-accueil"), jours);  // la largeur du graphique a changé
}
// Tableau de bord en direct : actualisé chaque minute tant qu'il est affiché (et la page visible)
setInterval(() => {
  if (!document.hidden && document.getElementById("accueil")?.classList.contains("actif")) accueil().catch(() => {});
}, 60000);

/* ------------------------------------------------------------ consommation par année (kWh / €) */
const PALETTE = ["#6EE52E", "#4488FF", "#e5a344", "#a678e8", "#e05a8a", "#5bc0de", "#c9d05a"];
const MOIS = ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."];
const CONSO = { unite: localStorage.getItem("lt-unite") || "kwh", debut: localStorage.getItem("lt-debut") || "1/1",
  jours: [], grilles: [], periodes: [], rep: null, courbes: null, glissant: 0, pmax: null, arrivee: null };
const ajouterJours = (s, n) => { const d = new Date(s + "T12:00:00"); d.setDate(d.getDate() + n); return iso(d); };
const ajouterMois = (s, n) => { const [a, m, j] = s.split("-").map(Number); const d = new Date(a, m - 1 + n, 1, 12); d.setDate(Math.min(j, new Date(d.getFullYear(), d.getMonth() + 1, 0).getDate())); return iso(d); };
const anMoins1 = (s) => (s.slice(5) === "02-29" ? `${Number(s.slice(0, 4)) - 1}-02-28` : `${Number(s.slice(0, 4)) - 1}${s.slice(4)}`);
const nbJours = (a, b) => Math.round((new Date(b + "T12:00:00") - new Date(a + "T12:00:00")) / 864e5) + 1;
const enEuro = () => CONSO.unite === "eur";
const fmtU = (v, d) => (enEuro() ? eur(v) : `${nf(v, d ?? (Math.abs(v) >= 100 ? 0 : 1))} kWh`);

function prixDu(jour, c, t) {
  const g = CONSO.grilles.find((x) => x.debut <= jour);
  return g ? g.prix[c]?.[t] ?? null : null;
}
/** Valeur d'un jour : total, hc, hp, ou « BLEU-HC »… (kWh ou €) */
function val(j, k) {
  const m = /^(BLEU|BLANC|ROUGE)-(HC|HP)$/.exec(k);
  if (m) {
    const kwh = j.detail?.[m[1]]?.[m[2]] || 0;
    if (!enEuro()) return kwh;
    const p = prixDu(j.jour, m[1], m[2]);
    return kwh && p !== null ? kwh * p : 0;
  }
  const champ = enEuro() ? { total: "cout", hc: "cout_hc", hp: "cout_hp" }[k] : { total: "total_kwh", hc: "hc_kwh", hp: "hp_kwh" }[k];
  return j[champ] || 0;
}
function somme(a, b, k = "total") {
  let s = 0, n = 0;
  for (const j of CONSO.jours) if (j.jour >= a && j.jour <= b && (enEuro() ? j.cout : j.total_kwh) !== null) { s += val(j, k); n++; }
  return { s, n };
}

function calculerPeriodes(debutTexte = CONSO.debut) {
  const J = CONSO.jours.filter((j) => j.total_kwh !== null && j.jour < iso(new Date()));
  if (!J.length) return [];
  const premier = J[0].jour, dernier = J[J.length - 1].jour;
  const m = /^(\d{1,2})\/(\d{1,2})$/.exec(debutTexte.trim()) || [0, 1, 1];
  const jj = Math.min(28, Math.max(1, +m[1])), mm = Math.min(12, Math.max(1, +m[2]));
  const civile = jj === 1 && mm === 1;
  const debutDe = (a) => `${a}-${String(mm).padStart(2, "0")}-${String(jj).padStart(2, "0")}`;
  let a = Number(premier.slice(0, 4));
  if (debutDe(a) > premier) a--;
  const out = [], arr = CONSO.arrivee;
  for (; debutDe(a) <= dernier; a++) {
    const debut = debutDe(a), fin = ajouterJours(debutDe(a + 1), -1), finEff = fin < dernier ? fin : dernier;
    // Période de l'arrivée dans le logement : elle ne compte qu'à partir de ce jour
    const debutEff = arr && arr > debut && arr <= finEff ? arr : debut;
    out.push({ nom: civile ? String(a) : `${a}-${a + 1}`, debut, debutEff, fin, finEff, an: a });
  }
  out.reverse().forEach((p, i) => (p.c = PALETTE[i % PALETTE.length]));
  return out;
}

function svgVide(el, texte) { el.innerHTML = `<div class="note" style="padding:40px;text-align:center">${texte}</div>`; }

/** Maximum d'axe arrondi : quatre graduations rondes (1, 2, 2,5 ou 5 × 10^n) */
function arrondiMax(v) {
  const brut = Math.max(v, 1e-9) / 4, p = 10 ** Math.floor(Math.log10(brut));
  return [1, 2, 2.5, 5, 10].find((f) => f * p >= brut) * p * 4;
}
function axeY(W, H, g, b, max, fmt) {
  let s = "";
  for (let k = 0; k <= 4; k++) {
    const v = (max * k) / 4, y = H - b - (v / max) * (H - b - 10);
    s += `<line x1="${g}" x2="${W}" y1="${y}" y2="${y}" stroke="var(--bord)" stroke-dasharray="3 4"/><text x="${g - 6}" y="${y + 4}" text-anchor="end">${fmt(v)}</text>`;
  }
  return s;
}
const fmtAxe = (v) => (enEuro() ? `${nf(v, v % 1 ? 1 : 0)} €` : nf(v, v % 1 ? 1 : 0));

function barresGroupees(el, etiquettes, series, { fmt = fmtU, axe = fmtAxe } = {}) {
  const W = el.clientWidth || 900, H = el.clientHeight || 340, g = 52, b = 24;
  const max = arrondiMax(Math.max(1e-9, ...series.flatMap((s) => s.valeurs.map((v) => v || 0))));
  const pas = (W - g) / etiquettes.length, lb = Math.max(2, (pas * 0.8) / Math.max(1, series.length));
  let s = axeY(W, H, g, b, max, axe);
  const textes = {};
  etiquettes.forEach((e, i) => {
    const x0 = g + i * pas + pas * 0.1;
    series.forEach((se, k) => {
      const v = se.valeurs[i];
      if (!v) return;
      const h = (v / max) * (H - b - 10), id = `${i}-${k}`;
      s += `<rect x="${x0 + k * lb}" y="${H - b - h}" width="${lb - 1}" height="${h}" rx="2" fill="${se.c}" data-bulle="${id}"/>`;
      textes[id] = `<b>${esc(se.nom)} · ${esc(e)}</b><br>${fmt(v)}`;
    });
    s += `<text x="${g + i * pas + pas / 2}" y="${H - 6}" text-anchor="middle">${esc(e)}</text>`;
  });
  el.innerHTML = `<svg viewBox="0 0 ${W} ${H}" preserveAspectRatio="none">${s}</svg>`;
  brancherBulles(el, textes);
}

function courbes(el, etiquettes, series, { ref, fmt = fmtU, axe = fmtAxe, points = true } = {}) {
  const W = el.clientWidth || 900, H = el.clientHeight || 340, g = 52, b = 24;
  const max = arrondiMax(Math.max((ref || 0) * 1.05, 1e-9, ...series.flatMap((s) => s.valeurs.map((v) => v || 0))));
  const n = etiquettes.length, pas = (W - g - 10) / Math.max(1, n - 1);
  const X = (i) => g + 5 + i * pas, Y = (v) => H - b - (v / max) * (H - b - 10);
  let s = axeY(W, H, g, b, max, axe);
  const saut = Math.max(1, Math.ceil(n / 14));
  etiquettes.forEach((e, i) => { if (i % saut === 0) s += `<text x="${X(i)}" y="${H - 6}" text-anchor="middle">${esc(e)}</text>`; });
  if (ref) s += `<line x1="${g}" x2="${W}" y1="${Y(ref)}" y2="${Y(ref)}" stroke="var(--violet)" stroke-dasharray="6 4"/><text x="${W - 4}" y="${Y(ref) - 5}" text-anchor="end" style="fill:var(--violet)">Puissance souscrite : ${nf(ref, 0)} kVA</text>`;
  const textes = {};
  series.forEach((se, k) => {
    let d = "", stylo = false;
    se.valeurs.forEach((v, i) => {
      if (v === null || v === undefined) { stylo = false; return; }
      d += `${stylo ? "L" : "M"}${X(i).toFixed(1)},${Y(v).toFixed(1)}`;
      stylo = true;
    });
    s += `<path d="${d}" fill="none" stroke="${se.c}" stroke-width="2" stroke-linejoin="round"/>`;
    se.valeurs.forEach((v, i) => {
      if (v === null || v === undefined) return;
      const id = `${k}-${i}`;
      textes[id] = `<b>${esc(se.nom)} · ${esc(se.etiquettes ? se.etiquettes[i] : etiquettes[i])}</b><br>${fmt(v)}`;
      s += `<circle cx="${X(i)}" cy="${Y(v)}" r="${points ? 4 : 6}" fill="${points ? se.c : "transparent"}" data-bulle="${id}"/>`;
    });
  });
  el.innerHTML = `<svg viewBox="0 0 ${W} ${H}" preserveAspectRatio="none">${s}</svg>`;
  brancherBulles(el, textes);
}

function anneau(hc, hp) {
  const t = hc + hp || 1, a = (hc / t) * 2 * Math.PI, r = 80, cx = 110, cy = 110;
  const x = cx + r * Math.sin(a), y = cy - r * Math.cos(a), grand = a > Math.PI ? 1 : 0;
  const arcHc = hc <= 0 ? "" : hp <= 0 ? `<circle cx="${cx}" cy="${cy}" r="${r}" fill="none" stroke="var(--hc)" stroke-width="34"/>`
    : `<path d="M${cx},${cy - r} A${r},${r} 0 ${grand} 1 ${x},${y}" fill="none" stroke="var(--hc)" stroke-width="34"/>`;
  return `<svg class="anneau" viewBox="0 0 220 220"><circle cx="${cx}" cy="${cy}" r="${r}" fill="none" stroke="var(--hp)" stroke-width="34"/>${arcHc}
    <text x="${cx}" y="${cy - 4}" text-anchor="middle" font-size="22" font-weight="700">${hc + hp ? `${nf((hc / t) * 100, 1)} %` : "—"}</text>
    <text x="${cx}" y="${cy + 18}" text-anchor="middle" font-size="12" style="fill:var(--doux)">heures creuses</text></svg>`;
}

function choix(el, elements, actifs, rappel, multiple = false) {
  el.innerHTML = elements.map((e) => `<button style="--c:${e.c || "var(--accent)"}" class="${actifs.includes(e.cle) ? "actif" : ""}" data-cle="${esc(e.cle)}">${esc(e.nom)}</button>`).join("");
  el.querySelectorAll("button").forEach((b) => b.onclick = () => {
    const k = b.dataset.cle;
    const n = multiple ? (actifs.includes(k) ? actifs.filter((x) => x !== k) : [...actifs, k]) : [k];
    rappel(n.length ? n : actifs);
  });
}

function dessinerConso() {
  const P = CONSO.periodes, U = enEuro();
  document.querySelectorAll("#a-unite button").forEach((b) => b.classList.toggle("actif", b.dataset.unite === CONSO.unite));
  $("#a-debut").value = CONSO.debut === "1/1" ? "" : CONSO.debut;
  $("#a-arrivee").value = CONSO.arrivee || "";
  $("#a-titre").textContent = CONSO.debut === "1/1" ? "Consommation par période de contrat" : `Consommation par période de contrat, à partir du ${CONSO.debut}`;
  if (!P.length) {
    $("#a-annees").innerHTML = $("#a-periodes").innerHTML = "<p class=\"note\">Pas encore de jour complet en base.</p>";
    return;
  }
  // 1. Cartes par année civile, puis par période de contrat (repartant chaque année à la date du contrat)
  $("#a-annees").innerHTML = cartesPeriodes(calculerPeriodes("1/1"));
  $("#a-periodes").innerHTML = CONSO.debut === "1/1"
    ? "<p class=\"note\">Indiquez la date de début de votre contrat (par exemple <b>13/10</b>) : chaque période repart à cette date, comme vos factures et votre échéancier de mensualités.</p>"
    : cartesPeriodes(P);

  // 2. Répartition HC/HP et par couleur
  dessinerAnalyses(P, U);
}
function cartesPeriodes(P) {
  const U = enEuro();
  return P.map((p) => {
    const deb = p.debutEff, cur = somme(deb, p.finEff), hc = somme(deb, p.finEff, "hc").s, hp = somme(deb, p.finEff, "hp").s;
    const prec = somme(anMoins1(deb), anMoins1(p.finEff)), attendus = nbJours(deb, p.finEff);
    const arrive = CONSO.arrivee && p.finEff >= CONSO.arrivee && anMoins1(deb) < CONSO.arrivee;  // autre logement un an avant
    const evo = !arrive && prec.n >= attendus * 0.9 && prec.s > 0 ? ((cur.s - prec.s) / prec.s) * 100 : null;
    const kwh = U ? (() => { const s = CONSO.unite; CONSO.unite = "kwh"; const v = CONSO.jours.reduce((t, j) => t + (j.jour >= deb && j.jour <= p.finEff && j.cout !== null ? j.total_kwh || 0 : 0), 0); CONSO.unite = s; return v; })() : null;
    const seuls = CONSO.jours.filter((j) => j.jour >= deb && j.jour <= p.finEff && j.total_kwh !== null && j.hc_kwh === null).length;
    return `<div class="periode" style="--c:${p.c}"><h3>⚡ ${esc(p.nom)}</h3>
      <div class="dates">📅 ${jourFr(deb, { day: "2-digit", month: "2-digit", year: "numeric" })} → ${jourFr(p.finEff, { day: "2-digit", month: "2-digit", year: "numeric" })}</div>
      <div class="total">${U && !cur.n ? "—" : fmtU(cur.s, U ? 2 : 1)}</div>
      ${evo !== null ? `<div class="${evo > 0 ? "hausse" : "baisse"}">${evo > 0 ? "↗ +" : "↘ "}${nf(evo, 1)} % <span class="note">vs même période N-1</span></div>` : `<div class="note">${arrive ? `pas de comparaison N-1 (arrivée le ${dateFr(CONSO.arrivee)})` : "pas de comparaison N-1 (données incomplètes)"}</div>`}
      <div class="detail">${ETAT?.option === "BASE" ? "" : hc + hp || !seuls ? `HC ${fmtU(hc)} · HP ${fmtU(hp)}<br>` : ""}${seuls ? `Sans HC/HP ni coût : ${seuls} jour${seuls > 1 ? "s" : ""}<br>` : ""}
        ${U ? `Prix moyen : ${kwh ? nf(cur.s / kwh, 4) : "—"} €/kWh` : `Moyenne : ${nf(cur.s / Math.max(1, cur.n), 2)} kWh/jour`}<br>
        ${cur.n} jour${cur.n > 1 ? "s" : ""} de données sur ${attendus}</div></div>`;
  }).join("");
}
function dessinerAnalyses(P, U) {
  if (!P.some((p) => p.nom === CONSO.rep)) CONSO.rep = P[0].nom;
  choix($("#a-rep-choix"), P.map((p) => ({ cle: p.nom, nom: p.nom, c: p.c })), [CONSO.rep], (n) => { CONSO.rep = n[0]; dessinerConso(); });
  const pr = P.find((p) => p.nom === CONSO.rep);
  const hc = somme(pr.debutEff, pr.finEff, "hc").s, hp = somme(pr.debutEff, pr.finEff, "hp").s;
  const lignes = COUL_AFF().map((c) => {
    const jc = CONSO.jours.filter((j) => j.jour >= pr.debutEff && j.jour <= pr.finEff && (horsTempo() ? j.total_kwh !== null : j.couleur === c)).length;
    const vhc = somme(pr.debutEff, pr.finEff, `${c}-HC`).s, vhp = somme(pr.debutEff, pr.finEff, `${c}-HP`).s;
    return `<tr><td>${horsTempo() ? `Option ${libOption()}` : `<i class="puce ${c}"></i>${LIB[c]}`}</td><td>${jc}</td><td>${fmtU(vhc)}</td><td>${fmtU(vhp)}</td><td><b>${fmtU(vhc + vhp)}</b></td><td>${hc + hp ? nf(((vhc + vhp) / (hc + hp)) * 100, 1) + " %" : "—"}</td></tr>`;
  }).join("");
  $("#a-repartition").innerHTML = `<div>${anneau(hc, hp)}<div class="legende" style="justify-content:center"><span><i style="background:var(--hc)"></i>HC ${fmtU(hc)}</span><span><i style="background:var(--hp)"></i>HP ${fmtU(hp)}</span></div></div>
    <div class="tableau-defile"><table><thead><tr><th>${horsTempo() ? "Option" : "Couleur"}</th><th>Jours</th><th>HC</th><th>HP</th><th>Total</th><th>Part</th></tr></thead><tbody>${lignes}</tbody></table>
    ${U ? "<p class=\"note\">Coût par couleur : kWh de chaque index × prix de la grille en vigueur ce jour-là.</p>" : ""}</div>`;

  // 3. Comparaison mensuelle par année civile
  const annees = [...new Set(CONSO.jours.filter((j) => j.total_kwh !== null).map((j) => j.jour.slice(0, 4)))].sort();
  const parMois = (a, m) => somme(`${a}-${String(m + 1).padStart(2, "0")}-01`, `${a}-${String(m + 1).padStart(2, "0")}-31`).s;
  const seriesAn = annees.map((a, i) => ({ nom: a, c: PALETTE[(annees.length - 1 - i) % PALETTE.length], valeurs: MOIS.map((_, m) => parMois(a, m)) }));
  barresGroupees($("#a-mois-barres"), MOIS, seriesAn);
  $("#a-mois-legende").innerHTML = seriesAn.map((s) => `<span><i style="background:${s.c}"></i>${s.nom}</span>`).join("");

  // 4. Évolution mensuelle par période
  CONSO.courbes = (CONSO.courbes || P.map((p) => p.nom)).filter((n) => P.some((p) => p.nom === n));
  if (!CONSO.courbes.length) CONSO.courbes = P.map((p) => p.nom);
  choix($("#a-courbe-choix"), P.map((p) => ({ cle: p.nom, nom: p.nom, c: p.c })), CONSO.courbes, (n) => { CONSO.courbes = n; dessinerConso(); }, true);
  const ref0 = P[P.length - 1].debut;
  const etiq = Array.from({ length: 12 }, (_, i) => { const d = ajouterMois(ref0, i); return d.endsWith("-01") ? MOIS[+d.slice(5, 7) - 1] : jourFr(d, { day: "2-digit", month: "2-digit" }); });
  courbes($("#a-mois-courbe"), etiq, P.filter((p) => CONSO.courbes.includes(p.nom)).map((p) => ({
    nom: p.nom, c: p.c, valeurs: Array.from({ length: 12 }, (_, i) => {
      const a = ajouterMois(p.debut, i), b = ajouterJours(ajouterMois(p.debut, i + 1), -1);
      if (a > p.finEff) return null;
      const r = somme(a, b < p.finEff ? b : p.finEff);
      return r.n ? r.s : null;
    }),
  })));

  // 5. HC/HP par mois, 12 mois glissants
  const dernier = P[0].finEff, moisFin = dernier.slice(0, 7) + "-01";
  choix($("#a-glissant-choix"), [0, 1].map((k) => {
    const a = ajouterMois(moisFin, -11 - 12 * k), b = ajouterMois(moisFin, -12 * k);
    return { cle: String(k), nom: `12 mois (${jourFr(a, { month: "short", year: "numeric" })} → ${jourFr(b, { month: "short", year: "numeric" })})` };
  }), [String(CONSO.glissant)], (n) => { CONSO.glissant = +n[0]; dessinerConso(); });
  const moisG = Array.from({ length: 12 }, (_, i) => ajouterMois(moisFin, i - 11 - 12 * CONSO.glissant));
  const finMois = (d) => ajouterJours(ajouterMois(d, 1), -1);
  barresGroupees($("#a-glissant"), moisG.map((d) => `${MOIS[+d.slice(5, 7) - 1]} ${d.slice(2, 4)}`), [
    { nom: "HC", c: "var(--hc)", valeurs: moisG.map((d) => somme(d, finMois(d), "hc").s) },
    { nom: "HP", c: "var(--hp)", valeurs: moisG.map((d) => somme(d, finMois(d), "hp").s) },
  ]);
  $("#a-glissant-legende").innerHTML = `<span><i style="background:var(--hc)"></i>Heures creuses</span><span><i style="background:var(--hp)"></i>Heures pleines</span>`;

  // 6. Pics de puissance max (kVA, dans les deux unités)
  const anP = [...new Set(CONSO.jours.filter((j) => j.pmax_va).map((j) => j.jour.slice(0, 4)))].sort().reverse();
  if (!anP.length) { svgVide($("#a-pmax"), "Pas encore de puissance max en base."); $("#a-pmax-choix").innerHTML = ""; return; }
  if (!anP.includes(CONSO.pmax)) CONSO.pmax = anP[0];
  choix($("#a-pmax-choix"), anP.map((a, i) => ({ cle: a, nom: a, c: "#e5545f" })), [CONSO.pmax], (n) => { CONSO.pmax = n[0]; dessinerConso(); });
  const jp = CONSO.jours.filter((j) => j.jour.startsWith(CONSO.pmax) && j.pmax_va);
  courbes($("#a-pmax"), jp.map((j) => jourFr(j.jour, { day: "numeric", month: "numeric" })), [{
    nom: CONSO.pmax, c: "#e5545f", valeurs: jp.map((j) => j.pmax_va / 1000),
    etiquettes: jp.map((j) => `${jourFr(j.jour, { weekday: "short", day: "numeric", month: "short" })} à ${heureFr(j.pmax_heure)}`),
  }], { ref: ETAT?.puissance_souscrite_kva, fmt: (v) => `${nf(v, 2)} kVA`, axe: (v) => nf(v, 1), points: jp.length < 60 });
}

async function conso() {
  const [jours, grilles] = await Promise.all([api(`api/jours?debut=2000-01-01&fin=${iso(new Date())}`), api("api/prix")]);
  CONSO.jours = jours;
  CONSO.grilles = grilles;
  CONSO.periodes = calculerPeriodes();
  dessinerConso();
}
document.querySelectorAll("#a-unite button").forEach((b) => b.onclick = () => {
  CONSO.unite = b.dataset.unite;
  localStorage.setItem("lt-unite", CONSO.unite);
  dessinerConso();
});
$("#a-debut").addEventListener("change", (ev) => {
  const v = ev.target.value.trim() || "1/1";
  if (!/^\d{1,2}\/\d{1,2}$/.test(v)) { ev.target.value = CONSO.debut; return; }
  CONSO.debut = v;
  localStorage.setItem("lt-debut", v);
  enregistrerDebutPeriode(v);
  CONSO.periodes = calculerPeriodes();
  dessinerConso();
});

$("#a-arrivee").addEventListener("change", async (ev) => {
  const v = ev.target.value || null;
  try {
    await api("api/reglages", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ arrivee: v }) });
  } catch (e) { alert(e.message); ev.target.value = CONSO.arrivee || ""; return; }
  CONSO.arrivee = v;
  CONSO.periodes = calculerPeriodes();
  dessinerConso();
});
// Début de période gardé aussi par l'add-on (solde et régularisation publiés en MQTT, même sans navigateur ouvert)
function enregistrerDebutPeriode(v) {
  if (ETAT?.lecture_seule) return;  // le choix reste propre à ce navigateur
  fetch("api/reglages", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ debut_periode: v }) })
    .catch((e) => console.error(e));
}
api("api/reglages").then(async (r) => {
  await etatPret;
  CONSO.arrivee = r.arrivee || null;
  if (CONSO.jours.length) CONSO.periodes = calculerPeriodes();
  const local = localStorage.getItem("lt-debut");
  if (local && local !== r.debut_periode) enregistrerDebutPeriode(local);
  else if (!local && r.debut_periode && r.debut_periode !== CONSO.debut) {
    CONSO.debut = r.debut_periode; localStorage.setItem("lt-debut", r.debut_periode);
    CONSO.periodes = CONSO.jours.length ? calculerPeriodes() : CONSO.periodes;
  }
}).catch((e) => console.error(e));

/* ------------------------------------------------------------ bilan par mois et mensualité */
const STATUT = { economie: "Économie", normal: "Normal", depassement: "Dépassement" };
const MOISP = { periode: null, bilan: null };
const badge = (st) => `<span class="badge ${st || "aucun"}">${st ? STATUT[st] : "—"}</span>`;
const moisFr = (s, long = true) => new Date(s.slice(0, 7) + "-15T12:00:00").toLocaleDateString("fr-FR", { month: long ? "long" : "short", year: "numeric" });

async function mois() {
  if (!CONSO.jours.length) {
    const [jours, grilles] = await Promise.all([api(`api/jours?debut=2000-01-01&fin=${iso(new Date())}`), api("api/prix")]);
    CONSO.jours = jours; CONSO.grilles = grilles; CONSO.periodes = calculerPeriodes();
  }
  const P = CONSO.periodes;
  $("#m-debut-note").textContent = CONSO.debut === "1/1" ? "Année civile (réglable dans Consommation › Années : début du contrat)" : `Période de facturation à partir du ${CONSO.debut} (réglable dans Consommation › Années)`;
  if (!P.length) { $("#m-tuiles").innerHTML = "<p class=\"note\">Pas encore de jour complet en base.</p>"; await mensualites(); await tauxTaxes(); return; }
  if (!P.some((p) => p.nom === MOISP.periode)) MOISP.periode = P[0].nom;
  choix($("#m-choix"), P.map((p) => ({ cle: p.nom, nom: p.nom, c: p.c })), [MOISP.periode], (n) => { MOISP.periode = n[0]; mois(); });
  const p = P.find((x) => x.nom === MOISP.periode);
  const [b] = await Promise.all([api(`api/mois?debut=${p.debut}`), mensualites(), tauxTaxes()]);
  MOISP.bilan = b;
  dessinerMois(b);
  dessinerFacturation(b);
}

// « du 13 » / « jusqu'au 12 » : premier et dernier mois d'une période qui ne commence pas le 1er
const bornes = (m) => (m.du ? ` du ${+m.du.slice(8, 10)}` : m.au ? ` jusqu'au ${+m.au.slice(8, 10)}` : "");

function dessinerMois(b) {
  const M = b.mois, avecMens = M.some((m) => m.mensualite !== null);
  const sign = (v) => (v === null || v === undefined ? "—" : `${v > 0 ? "+" : ""}${eur(v)}`);
  const tuile = (l, v, s, cls = "") => `<div class="tuile"><div class="l">${l}</div><div class="v ${cls}">${v}</div><div class="s">${s || ""}</div></div>`;
  const conso = M.filter((m) => !m.a_venir && m.kwh !== null);
  $("#m-tuiles").innerHTML = [
    tuile("Consommation", `${nf(conso.reduce((s, m) => s + m.kwh, 0), 0)}<small>kWh</small>`, `${conso.length} mois avec des données`),
    tuile("Coût de la période", eur(b.cout), M.some((m) => m.estime && !m.a_venir) ? "consommation + abonnement ; mois en cours extrapolé à tout le mois" : "consommation + abonnement"),
    avecMens ? tuile("Mensualités prélevées", eur(b.paye), `${M.filter((m) => !m.a_venir && m.mensualite > 0).length} prélèvements`) : "",
    avecMens ? tuile("Solde à ce jour", sign(b.solde), b.solde >= 0 ? "en votre faveur (avance)" : "à votre charge (retard)", b.solde >= 0 ? "baisse" : "hausse") : "",
    avecMens && b.projection_fin !== null && M.some((m) => m.a_venir) ? tuile("Régularisation estimée", sign(b.projection_fin),
      (b.projection_fin >= 0 ? "remboursement probable en fin de période" : "complément probable en fin de période")
      + ({ an_dernier: " ; mois à venir au coût de l'an dernier", moyenne: " ; mois à venir au coût moyen de la période", mixte: " ; mois à venir au coût de l'an dernier, sinon au coût moyen" }[b.projection_source] || ""),
      b.projection_fin >= 0 ? "baisse" : "hausse") : "",
  ].join("");

  // Graphe : coût du mois (HC, HP, abonnement) et mensualité
  const el = $("#m-graphe");
  const W = el.clientWidth || 900, H = el.clientHeight || 340, g = 52, bas = 40;
  const totaux = M.map((m) => m.total || 0), mens = M.map((m) => m.mensualite || 0);
  const max = arrondiMax(Math.max(1, ...totaux, ...mens));
  const pas = (W - g) / M.length, lb = pas * 0.56, Y = (v) => H - bas - (v / max) * (H - bas - 10);
  let s = axeY(W, H, g, bas, max, (v) => `${nf(v, 0)} €`);
  const textes = {};
  M.forEach((m, i) => {
    const x = g + i * pas + (pas - lb) / 2;
    if (m.total !== null) {
      const ratio = m.cout ? m.cout_estime / m.cout : 1;  // mois incomplet : parts HC/HP au prorata
      const parts = [[m.abonnement, "var(--abonnement)"], [(m.cout_hc || 0) * ratio, "var(--hc)"], [(m.cout_hp || 0) * ratio, "var(--hp)"]];
      let y = H - bas;
      for (const [v, c] of parts) {
        if (!v) continue;
        const h = H - bas - Y(v);
        y -= h;
        s += `<rect x="${x}" y="${y}" width="${lb}" height="${h}" fill="${c}" ${m.estime || m.en_cours ? 'fill-opacity=".55"' : ""} data-bulle="${i}"/>`;
      }
    }
    if (m.mensualite > 0) s += `<line x1="${x - 6}" x2="${x + lb + 6}" y1="${Y(m.mensualite)}" y2="${Y(m.mensualite)}" stroke="var(--mensualite)" stroke-width="3"/>`;
    s += `<text x="${x + lb / 2}" y="${H - bas + 15}" text-anchor="middle">${moisFr(m.mois, false)}</text>`;
    if (m.statut) s += `<circle cx="${x + lb / 2}" cy="${H - bas + 28}" r="5" fill="${{ economie: "var(--ok)", normal: "var(--doux)", depassement: "var(--erreur)" }[m.statut]}"/>`;
    textes[i] = `<b>${moisFr(m.mois)}</b>${bornes(m)}${m.en_cours ? " (en cours)" : ""}<br>`
      + (m.total !== null ? `Consommation ${eur(m.cout_estime)}${m.estime ? " (estimée)" : ""} + abonnement ${eur(m.abonnement)} = <b>${eur(m.total)}</b><br>` : "Pas de données<br>")
      + (m.mensualite !== null ? `Mensualité ${eur(m.mensualite)} · écart ${sign(m.ecart)}` : "Mensualité non renseignée");
  });
  el.innerHTML = `<svg viewBox="0 0 ${W} ${H}" preserveAspectRatio="none">${s}</svg>`;
  brancherBulles(el, textes);

  $("#m-table").innerHTML = `<thead><tr><th>Mois</th><th>Jours</th><th>kWh</th><th>HC / HP kWh</th><th>Jours B / W / R</th><th>Consommation</th><th>Abonnement</th><th>Total</th><th>Mensualité</th><th>Écart</th><th>Statut</th><th>Solde cumulé</th></tr></thead><tbody>`
    + M.map((m) => `<tr class="${m.a_venir || m.avant_arrivee ? "a-venir" : ""} ${m.en_cours ? "en-cours" : ""}"><td>${moisFr(m.mois)}${bornes(m) ? `<br><span class="note">${bornes(m).trim()}</span>` : ""}</td>`
      + `<td>${m.a_venir || m.avant_arrivee ? "—" : `${m.jours_donnees}/${m.jours_mois}`}</td><td>${nf(m.kwh, 1)}${m.estime ? `<br><span class="note">≈ ${nf(m.kwh_estime, 0)} sur le mois</span>` : ""}</td>`
      + `<td>${nf(m.hc_kwh, 1)} / ${nf(m.hp_kwh, 1)}</td><td>${m.a_venir || m.avant_arrivee ? "—" : `${m.couleurs.BLEU} / ${m.couleurs.BLANC} / ${m.couleurs.ROUGE}`}</td>`
      + `<td>${m.cout_estime !== null ? (m.estime ? "≈ " : "") + eur(m.cout_estime) : "—"}</td><td>${m.a_venir || m.avant_arrivee ? "—" : eur(m.abonnement)}</td>`
      + `<td><b>${m.total !== null ? (m.estime ? "≈ " : "") + eur(m.total) : m.projection != null ? `<span class="note" title="${m.projection_source === "an_dernier" ? "Coût du même mois l'an dernier" : "Coût moyen par jour des mois connus de la période"}">≈ ${eur(m.projection)}</span>` : "—"}</b></td><td>${m.mensualite !== null ? eur(m.mensualite) : "—"}</td>`
      + `<td class="${m.ecart > 0 ? "baisse" : m.ecart < 0 ? "hausse" : ""}">${sign(m.ecart)}</td><td>${m.a_venir ? "à venir" : m.avant_arrivee ? "avant votre arrivée" : badge(m.statut)}</td>`
      + `<td class="${m.solde > 0 ? "baisse" : m.solde < 0 ? "hausse" : ""}">${sign(m.solde)}</td></tr>`).join("") + "</tbody>";
  $("#m-note").innerHTML = `Statut : <b>Économie</b> si le total du mois est au moins ${b.seuil * 100} % sous la mensualité, <b>Dépassement</b> s'il la dépasse de plus de ${b.seuil * 100} %, sinon <b>Normal</b>. `
    + "Un mois incomplet (≈) est estimé au prorata des jours connus. La période commence au jour exact réglé : le premier mois et la dernière ligne ne comptent que leurs jours de la période. "
    + "Mois à venir (≈ en gris) : coût du même mois l'an dernier s'il est connu en entier, sinon coût moyen par jour des mois connus. Le coût de la consommation vient des index et de la grille de prix Tempo ; l'abonnement est celui que vous avez saisi. "
    + "Les taxes déjà comprises dans les prix TTC du kWh ne sont pas recomptées."
    + (avecMens ? "" : " <b>Renseignez votre mensualité ci-dessous pour comparer.</b>");
}

const COULEURS_FACTURE = { energie: "#2fbf71", accise: "#f0a020", abonnement: "#3b82f6", tva: "#a855f7" };
function dessinerFacturation(b) {
  const f = b.facturation;
  if (!f) { $("#m-facturation").innerHTML = "<p class=\"note\">Pas encore de jour avec un coût sur cette période (grille de prix à appliquer dans Budget › Mon offre).</p>"; $("#m-taxes-total").textContent = ""; return; }
  $("#m-taxes-total").innerHTML = `Accise + TVA : <b>${eur(f.taxes)}</b> (${nf(f.part_taxes, 1)} % du total)`;
  $("#m-facturation").innerHTML = `<div class="barre-parts">${f.lignes.map((l) => `<span style="width:${Math.max(0, l.part)}%;background:${COULEURS_FACTURE[l.cle]}"></span>`).join("")}</div>
    <table class="facture"><tbody>${f.lignes.map((l) => `<tr><td><span class="pastille-couleur" style="background:${COULEURS_FACTURE[l.cle]}"></span><b>${l.libelle}</b><br><span class="note">${esc(l.detail).replace(/(\d)\.(\d)/g, "$1,$2")}</span></td><td>${nf(l.part, 1)} %</td><td><b>${eur(l.montant)}</b></td></tr>`).join("")}
    <tr class="total"><td>Total TTC</td><td></td><td>${eur(f.total_ttc)}</td></tr></tbody></table>
    <p class="note">Estimation sur ${f.jours} jour(s) du ${dateFr(b.facturation_debut)} au ${dateFr(b.facturation_fin)} (${nf(f.kwh, 0)} kWh). Les prix étant TTC, ces montants sont <b>déjà inclus</b> dans le total : ils ne s'y ajoutent pas.
    L'accise et la TVA sont calculées avec les taux en vigueur chaque jour (réglables ci-dessous). La CTA, calculée par le fournisseur sur la part acheminement de l'abonnement, reste comprise dans l'abonnement HT.
    ${f.abonnement_connu ? "" : "<b>Abonnement inconnu</b> : appliquez une offre (Budget › Mon offre) ou saisissez l'abonnement avec la mensualité."}</p>`;
}

async function tauxTaxes() {
  const L = await api("api/taxes");
  $("#l-taux").innerHTML = `<table><thead><tr><th>À partir du</th><th>Accise (c€/kWh HT)</th><th>TVA consommation</th><th>TVA abonnement</th><th></th></tr></thead><tbody>`
    + L.map((t) => `<tr><td>${dateFr(t.debut)}</td><td>${nf(t.accise, 3)}</td><td>${nf(t.tva, 1)} %</td><td>${nf(t.tva_abonnement, 1)} %</td><td>${L.length > 1 ? `<button class="danger admin" data-suppr-t="${t.debut}">Supprimer</button>` : ""}</td></tr>`).join("") + "</tbody></table>";
  $("#l-taux").querySelectorAll("[data-suppr-t]").forEach((bt) => bt.onclick = async () => {
    if (!confirm(`Supprimer les taux du ${dateFr(bt.dataset.supprT)} ?`)) return;
    await api(`api/taxes/${bt.dataset.supprT}`, { method: "DELETE" });
    mois();
  });
}
$("#f-taux").addEventListener("submit", async (ev) => {
  ev.preventDefault();
  try {
    await api("api/taxes", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(Object.fromEntries(new FormData(ev.target))) });
    $("#taux-msg").textContent = "Enregistré.";
    mois();
  } catch (e) { $("#taux-msg").textContent = e.message; }
});

async function mensualites() {
  const L = await api("api/mensualites");
  $("#l-mensualites").innerHTML = L.length
    ? `<table><thead><tr><th>À partir de</th><th>Mensualité</th><th>Abonnement / mois</th><th></th></tr></thead><tbody>`
      + L.map((c) => `<tr><td>${moisFr(c.debut)}</td><td>${eur(c.mensualite)}</td><td>${c.abonnement ? eur(c.abonnement) : "—"}</td><td><button class="danger admin" data-suppr-m="${c.debut}">Supprimer</button></td></tr>`).join("") + "</tbody></table>"
    : "<p class=\"note\">Aucune mensualité enregistrée.</p>";
  $("#l-mensualites").querySelectorAll("[data-suppr-m]").forEach((bt) => bt.onclick = async () => {
    if (!confirm(`Supprimer la mensualité de ${moisFr(bt.dataset.supprM)} ?`)) return;
    await api(`api/mensualites/${bt.dataset.supprM}`, { method: "DELETE" });
    mois();
  });
}
$("#f-mensualite").addEventListener("submit", async (ev) => {
  ev.preventDefault();
  const f = new FormData(ev.target);
  try {
    await api("api/mensualites", { method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ debut: f.get("debut") + "-01", mensualite: f.get("mensualite"), abonnement: f.get("abonnement") || 0 }) });
    $("#mens-msg").textContent = "Enregistrée.";
    mois();
  } catch (e) { $("#mens-msg").textContent = e.message; }
});

/* ------------------------------------------------------------ catalogue des offres, contrat, contribution */
const CHAMPS_PRIX = {
  base_price: "Base", hc_price: "HC", hp_price: "HP", base_price_weekend: "Base WE", hc_price_weekend: "HC WE", hp_price_weekend: "HP WE",
  tempo_blue_hc: "Bleu HC", tempo_blue_hp: "Bleu HP", tempo_white_hc: "Blanc HC", tempo_white_hp: "Blanc HP", tempo_red_hc: "Rouge HC", tempo_red_hp: "Rouge HP",
  ejp_normal: "Normal", ejp_peak: "Pointe", hsc_price_summer: "Super creuses été", hsc_price_winter: "Super creuses hiver", hc_price_summer: "HC été", hp_price_summer: "HP été", hc_price_winter: "HC hiver", hp_price_winter: "HP hiver",
  peak_day_price: "Jour de pointe",
  flex_normal_hc: "Normal HC", flex_normal_hp: "Normal HP", flex_sobriete_hc: "Sobriété HC", flex_sobriete_hp: "Sobriété HP",
  flex_bonus_hc: "Bonus HC", flex_bonus_hp: "Bonus HP",
};
const CAT = { resume: null, fournisseur: null, type: "", verif: null };
const dateFr = (s) => (s ? jourFr(s, { day: "2-digit", month: "2-digit", year: "numeric" }) : "…");
async function copier(texte) {
  try { await navigator.clipboard.writeText(texte); return true; } catch (e) {
    const t = document.createElement("textarea"); t.value = texte; document.body.appendChild(t); t.select();
    const ok = document.execCommand("copy"); t.remove(); return ok;
  }
}
function tableVariantes(variantes, extra = []) {
  const champs = Object.keys(CHAMPS_PRIX).filter((c) => variantes.some((v) => v[c] !== undefined && v[c] !== null));
  return `<table><thead><tr>${extra.map((e) => `<th>${e.titre}</th>`).join("")}<th>Puissance</th><th>Abonnement</th>${champs.map((c) => `<th>${CHAMPS_PRIX[c]}</th>`).join("")}</tr></thead><tbody>`
    + variantes.map((v) => `<tr>${extra.map((e) => `<td>${e.valeur(v)}</td>`).join("")}<td>${v.power_kva} kVA</td><td>${eur(v.subscription_price)}/mois</td>${champs.map((c) => `<td>${v[c] !== undefined ? nf(v[c], 4) : "—"}</td>`).join("")}</tr>`).join("")
    + "</tbody></table>";
}

/* Mon offre (Budget › Mon offre) */
async function contratUI() {
  const [resume, etat] = await Promise.all([api("api/offres/resume"), api("api/contrat")]);
  CAT.resume = resume;
  const c = etat.contrat;
  $("#o-actuel").innerHTML = c
    ? `<span>Offre appliquée : <b>${esc(c.fournisseur)} · ${esc(c.offre)} · ${c.puissance} kVA</b></span><span>le ${new Date(c.applique_le).toLocaleDateString("fr-FR")}</span><span>${c.grilles} grille(s) datée(s)</span>`
    : "<span>Aucune offre du catalogue appliquée : les prix viennent de la saisie manuelle ci-dessous.</span>";
  const typeOk = TYPE_OPTION[ETAT?.option || "TEMPO"], nomType = resume.types?.[typeOk] || typeOk;
  const tempo = resume.fournisseurs.filter((f) => f.types[typeOk]);
  const autres = resume.fournisseurs.filter((f) => !f.types[typeOk]);
  const sel = $("#o-fournisseur");
  const choisi = c?.fournisseur || (tempo[0] && tempo[0].nom);
  sel.innerHTML = `<optgroup label="Avec une offre ${esc(nomType)}">${tempo.map((f) => `<option${f.nom === choisi ? " selected" : ""}>${esc(f.nom)}</option>`).join("")}</optgroup>`
    + `<optgroup label="Sans offre ${esc(nomType)}">${autres.map((f) => `<option>${esc(f.nom)}</option>`).join("")}</optgroup>`;
  await contratOffres(c, etat.puissance_compteur);
  $("#o-abonnements").innerHTML = etat.abonnements.length
    ? `<h3 class="sous-titre">Abonnements appliqués</h3><table><thead><tr><th>À partir du</th><th>Abonnement</th></tr></thead><tbody>${etat.abonnements.map((a) => `<tr><td>${a.debut === "2000-01-01" ? "origine" : dateFr(a.debut)}</td><td>${eur(a.montant)}/mois</td></tr>`).join("")}</tbody></table>`
    : "";
}
// Offre choisie dans « Mon offre » : valeur « TYPE|nom » (une même offre peut exister en plusieurs types)
const choixOffre = () => { const v = $("#o-offre").value || ""; const i = v.indexOf("|"); return { type: v.slice(0, i), offre: v.slice(i + 1) }; };
async function contratOffres(c, kvaCompteur) {
  if (kvaCompteur) CAT.kva = kvaCompteur;
  const f = $("#o-fournisseur").value;
  const offres = await api(`api/offres?fournisseur=${encodeURIComponent(f)}`);
  const so = $("#o-offre");
  const cle = (o) => `${o.offer_type}|${o.offer_name}`;
  const uniques = [...new Map(offres.map((o) => [cle(o), o])).values()];
  // Offres applicables : celles du type de l'option du compteur (Tempo, HC/HP ou Base)
  const typeOk = TYPE_OPTION[ETAT?.option || "TEMPO"], nomType = CAT.resume?.types[typeOk] || typeOk;
  const tempo = uniques.filter((o) => o.offer_type === typeOk), autres = uniques.filter((o) => o.offer_type !== typeOk);
  const voulue = c?.offre ? `${c.type || "TEMPO"}|${c.offre}` : null;
  const opt = (o) => `<option value="${esc(cle(o))}"${cle(o) === voulue ? " selected" : ""}>${esc(o.offer_name)}${o.offer_type !== typeOk ? ` (${CAT.resume?.types[o.offer_type] || o.offer_type})` : ""}</option>`;
  so.innerHTML = (tempo.length ? `<optgroup label="Offres ${esc(nomType)} (applicables)">${tempo.map(opt).join("")}</optgroup>` : "")
    + (autres.length ? `<optgroup label="Autres offres (consultation seulement)">${autres.map(opt).join("")}</optgroup>` : "")
    || "<option value=\"\">aucune offre active</option>";
  const { type, offre } = choixOffre();
  const kvas = [...new Set(offres.filter((o) => o.offer_type === type && o.offer_name === offre).flatMap((o) => o.power_variants.map((v) => v.power_kva)))].sort((x, y) => x - y);
  const voulu = c?.puissance || CAT.kva;
  $("#o-puissance").innerHTML = kvas.map((k) => `<option value="${k}"${k === voulu ? " selected" : ""}>${k} kVA${k === CAT.kva ? " (compteur)" : ""}</option>`).join("");
  const applicable = type === typeOk && kvas.length > 0;
  $("#o-appliquer").disabled = !applicable;
  $("#o-pourquoi").textContent = applicable ? "" : !uniques.length ? `${f} n'a aucune offre active dans le catalogue.`
    : `Votre compteur est en option ${nomType} : seules les offres ${nomType} servent au calcul des coûts.${tempo.length ? "" : ` ${f} n'en a pas dans le catalogue (Budget › Catalogue pour en proposer une).`} Les autres offres sont affichées pour consultation.`;
  await contratApercu();
}
async function contratApercu() {
  const { type, offre } = choixOffre();
  if (!offre || !$("#o-puissance").value) { $("#o-apercu").innerHTML = ""; return; }
  const q = new URLSearchParams({ fournisseur: $("#o-fournisseur").value, offre, type, puissance: $("#o-puissance").value });
  const h = await api(`api/contrat/apercu?${q}`);
  $("#o-apercu").innerHTML = h.length
    ? tableVariantes(h.slice().reverse(), [{ titre: "Offre", valeur: (v) => esc(v.offer_name) }, { titre: "Période", valeur: (v) => `${v.valid_from ? dateFr(v.valid_from) : "origine"} → ${v.valid_until ? dateFr(v.valid_until) : "aujourd'hui"}` }])
      + "<p class=\"note\">Avant la première grille de l'offre, les grilles précédentes du même fournisseur et du même type sont reprises (offre renommée).</p>"
    : "<p class=\"note\">Aucune grille pour cette puissance.</p>";
}
$("#o-fournisseur").onchange = () => contratOffres(null, null);
$("#o-offre").onchange = () => { const x = choixOffre(); contratOffres({ ...x, puissance: +$("#o-puissance").value }, null); };
$("#o-puissance").onchange = contratApercu;
$("#o-appliquer").onclick = async () => {
  const { type, offre } = choixOffre();
  const corps = { fournisseur: $("#o-fournisseur").value, offre, type, puissance: +$("#o-puissance").value, remplacer: $("#o-remplacer").checked };
  if (!confirm(`Appliquer ${corps.fournisseur} · ${corps.offre} · ${corps.puissance} kVA ?${corps.remplacer ? "\nLa grille de prix actuelle sera remplacée." : ""}\nTous les coûts seront recalculés.`)) return;
  try {
    await api("api/contrat", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(corps) });
    $("#o-msg").textContent = "Offre appliquée : recalcul des coûts en cours.";
    CONSO.jours = [];
    prix();
  } catch (e) { $("#o-msg").textContent = e.message; }
};

/* Onglet Offres : consultation et contribution */
async function offres(recharger = true) {
  if (recharger || !CAT.resume) CAT.resume = await api("api/offres/resume");
  const R = CAT.resume;
  $("#c-info").innerHTML = `Catalogue ${R.source}, du ${R.genere_le ? new Date(R.genere_le).toLocaleDateString("fr-FR") : "?"}${R.contributions_locales ? ` · ${R.contributions_locales} contribution(s) locale(s) <a href="#" id="c-oublier" class="admin">annuler</a>` : ""}`;
  const oublier = $("#c-oublier");
  if (oublier) oublier.onclick = async (ev) => {
    ev.preventDefault();
    if (!confirm("Retirer de votre catalogue les contributions appliquées localement ? (une offre déjà appliquée garde ses prix)")) return;
    await api("api/contribution/oublier", { method: "POST" });
    offres(true);
  };
  if (!R.fournisseurs.some((f) => f.nom === CAT.fournisseur)) CAT.fournisseur = (R.fournisseurs.find((f) => f.nom === "EDF") || R.fournisseurs[0])?.nom;
  choix($("#c-fournisseurs"), R.fournisseurs.map((f) => ({ cle: f.nom, nom: f.nom, compte: f.actives })), [CAT.fournisseur], (n) => { CAT.fournisseur = n[0]; CAT.type = ""; offres(false); });
  $("#c-fournisseurs").querySelectorAll("button").forEach((b, i) => b.insertAdjacentHTML("afterbegin", `<span class="compte">${R.fournisseurs[i].actives}</span>`));
  const f = R.fournisseurs.find((x) => x.nom === CAT.fournisseur);
  const types = [{ cle: "", nom: "Tous" }, ...Object.entries(R.types).map(([t, lib]) => ({ cle: t, nom: lib, n: f?.types[t] || 0 }))];
  choix($("#c-types"), types, [CAT.type], (n) => { CAT.type = n[0]; offres(false); });
  $("#c-types").querySelectorAll("button").forEach((b, i) => { if (i) b.insertAdjacentHTML("afterbegin", `<span class="compte">${types[i].n}</span>`); });
  const liste = await api(`api/offres?fournisseur=${encodeURIComponent(CAT.fournisseur)}&type=${CAT.type}&historique=${$("#c-historique").checked ? 1 : 0}`);
  const auj = iso(new Date());
  $("#c-liste").innerHTML = liste.length ? liste.map((o) => {
    const finie = o.valid_until && o.valid_until < auj;
    return `<details class="offre ${finie ? "terminee" : ""}"><summary class="titre"><b>${esc(o.offer_name)}</b><span class="badge aucun">${R.types[o.offer_type]}</span>
      <span class="note">${o.valid_from ? "depuis le " + dateFr(o.valid_from) : "depuis l'origine"}${o.valid_until ? " jusqu'au " + dateFr(o.valid_until) : ""}${finie ? " · terminée" : ""}</span>
      ${o.offer_url ? `<a href="${esc(o.offer_url)}" target="_blank" rel="noopener">fiche de l'offre</a>` : ""}${icone("bas")}</summary>
      ${o.warning ? `<p class="note" style="padding:0 14px">⚠️ ${esc(o.warning)}</p>` : ""}
      ${o.source ? `<p class="note" style="padding:0 14px">Source : ${esc(o.source).replace(/https?:\/\/[^\s;]+/g, (u) => `<a href="${u}" target="_blank" rel="noopener">${u.split("/").pop() || u}</a>`)}</p>` : ""}<div class="tableau-defile">${tableVariantes(o.power_variants)}</div></details>`;
  }).join("") : "<p class=\"note\">Aucune offre pour ce choix.</p>";
  if (!$("#c-panneau-ia").hidden) panneauIA();
}
async function panneauIA() {
  $("#c-panneau-ia").hidden = false;
  $("#c-ia-fournisseur").textContent = CAT.fournisseur;
  $("#c-prompt").value = (await api(`api/contribution/prompt?fournisseur=${encodeURIComponent(CAT.fournisseur)}`)).texte;
}
$("#c-historique").onchange = () => offres(false);
$("#c-ia").onclick = async () => { await panneauIA(); $("#c-panneau-ia").scrollIntoView({ behavior: "smooth" }); };
$("#c-copier").onclick = async () => { $("#c-copie-msg").textContent = (await copier($("#c-prompt").value)) ? "Prompt copié." : "Copie impossible : sélectionnez le texte."; };
$("#c-actualiser").onclick = async () => {
  const r = await api("api/offres/actualiser", { method: "POST" });
  $("#c-info").textContent = `Catalogue : ${r.resultat}`;
  setTimeout(() => offres(true), 1200);
};
const ETAT_LIB = { nouvelle: "🆕 nouvelle grille", mise_a_jour: "✏️ mise à jour", identique: "= déjà connue", fin: "⛔ fin de validité" };
const corpsContribution = (extra = {}) => JSON.stringify({ texte: $("#c-json").value, fournisseur: CAT.fournisseur, source: $("#c-source").value, ...extra });
const selection = () => [...document.querySelectorAll("#c-rapport [data-index]")].filter((c) => c.checked).map((c) => +c.dataset.index);
function majBoutons() {
  const n = selection().length;
  ["#c-local", "#c-proposer"].forEach((id) => { const b = $(id); if (b) b.disabled = !n; });
  if ($("#c-local")) { $("#c-local").textContent = `Appliquer chez moi (${n})`; $("#c-proposer").textContent = `Proposer au catalogue commun (${n})`; }
}
$("#c-verifier").onclick = async () => {
  const v = await api("api/contribution/verifier", { method: "POST", headers: { "Content-Type": "application/json" }, body: corpsContribution() });
  CAT.verif = v;
  let h = v.ok ? "<p class=\"baisse\"><b>✅ Format valide</b></p>" : `<p class="hausse"><b>❌ Contribution invalide</b></p><ul class="erreurs">${v.erreurs.map((e) => `<li>${esc(e)}</li>`).join("")}</ul>`;
  if (v.avertissements.length) h += `<p><b>⚠️ Avertissements</b></p><ul class="avertissements">${v.avertissements.map((e) => `<li>${esc(e)}</li>`).join("")}</ul>`;
  if (v.ok) {
    h += `<p class="note">Cochez les offres à retenir. Par défaut, les offres déjà connues et celles dont un avertissement signale une erreur probable (prix isolé, champs ignorés, HC/HP inversés, abonnement décroissant) sont décochées.</p>`
      + `<table><thead><tr><th></th><th>Offre</th><th>Début</th><th>Fin</th><th>Puissances</th><th>Reprises de la grille existante</th><th>Effet</th></tr></thead><tbody>${v.differences.map((d) => `<tr>`
        + `<td><input type="checkbox" data-index="${d.index}"${d.retenue ? " checked" : ""}></td><td>${esc(d.offre)}${d.suspecte ? ' <span title="Avertissement : erreur probable">⚠️</span>' : ""}</td>`
        + `<td>${dateFr(d.valid_from)}</td><td>${d.valid_until ? dateFr(d.valid_until) : "—"}</td><td>${d.puissances}</td><td>${d.puissances_reprises.length ? d.puissances_reprises.join(", ") + " kVA" : "—"}</td><td>${ETAT_LIB[d.etat]}</td></tr>`).join("")}</tbody></table>`
      + `<div class="barre-outils" style="margin-top:12px"><button class="secondaire" id="c-local"></button><button class="ia" id="c-proposer"></button><span id="c-prop-msg" class="note"></span></div>
         <p class="note">« Appliquer chez moi » ajoute les offres cochées à votre catalogue tout de suite. « Proposer » ouvre une issue préremplie sur le dépôt public linky-tic-offres, avec les seules offres cochées, à envoyer avec votre compte GitHub : après relecture par un modérateur, les grilles arrivent chez tous les utilisateurs.</p>`;
  }
  $("#c-rapport").innerHTML = h;
  if (!v.ok) return;
  $("#c-rapport").querySelectorAll("[data-index]").forEach((c) => c.onchange = majBoutons);
  majBoutons();
  $("#c-local").onclick = async () => {
    try {
      await api("api/contribution/appliquer", { method: "POST", headers: { "Content-Type": "application/json" }, body: corpsContribution({ selection: selection() }) });
      $("#c-prop-msg").textContent = `${selection().length} offre(s) appliquée(s) dans votre catalogue.`; offres(true);
    } catch (e) { $("#c-prop-msg").textContent = e.message; }
  };
  $("#c-proposer").onclick = async () => {
    const w = window.open("about:blank", "_blank");  // ouverte tout de suite : sinon le navigateur bloque la fenêtre
    try {
      const r = await api("api/contribution/verifier", { method: "POST", headers: { "Content-Type": "application/json" }, body: corpsContribution({ selection: selection() }) });
      if (r.json_a_coller) {
        await copier(r.json_compact);
        $("#c-prop-msg").textContent = "JSON trop long pour le lien : il est copié, collez-le dans le champ « JSON des offres » de l'issue.";
      }
      if (w) w.location = r.issue_url; else window.open(r.issue_url, "_blank", "noopener");
    } catch (e) { if (w) w.close(); $("#c-prop-msg").textContent = e.message; }
  };
};

/* ------------------------------------------------------------ exports InfluxDB / VictoriaMetrics */
const EXPORTS = { influxdb: "InfluxDB", victoriametrics: "VictoriaMetrics" };
const DONNEES_EXPORT = { jours: "Jours (kWh, coûts, puissance max)", heures: "Heures (par couleur et tarif)", courbe: "Courbe 30 min" };
function carteExport(t, c) {
  const e = c.etat || {}, v2 = t === "influxdb" && c.version === "2.x";
  const champ = (cle, lib, val, aide = "", type = "text", ph = "") => `<label>${lib}<input name="${cle}" type="${type}" value="${esc(val ?? "")}" placeholder="${esc(ph)}">${aide ? `<span class="aide">${aide}</span>` : ""}</label>`;
  const secret = (cle, lib, defini) => champ(cle, lib, "", defini ? "Enregistré : laisser vide pour le garder." : "", "password", defini ? "•••••••• (enregistré)" : "");
  return `<details class="carte pli" data-export="${t}"><summary><span>${EXPORTS[t]}</span><small${c.probleme ? ' class="hausse"' : ""}>${c.probleme ? "à corriger" : c.actif ? "actif" : ""}</small>${icone("bas")}</summary>
  ${c.probleme ? `<p class="hausse">Export activé, mais ${esc(c.probleme)}</p>` : ""}<form class="formulaire">
    ${t === "influxdb" ? `<label>Version<select name="version"><option value="1.8"${!v2 ? " selected" : ""}>InfluxDB 1.8 (base, utilisateur)</option><option value="2.x"${v2 ? " selected" : ""}>InfluxDB 2.x (organisation, bucket, jeton)</option></select></label>` : ""}
    ${champ("url", "URL", c.url, t === "victoriametrics" ? "Par exemple http://192.168.1.10:8428" : "Par exemple http://192.168.1.10:8086", "text", "http://…")}
    ${v2 ? champ("organisation", "Organisation", c.organisation) + champ("bucket", "Bucket", c.bucket) + secret("jeton", "Jeton (API token)", c.jeton_defini)
         : champ("base", t === "victoriametrics" ? "Base (label db)" : "Base de données", c.base, t === "victoriametrics" ? "Ajoutée en label db sur chaque série" : "")
           + champ("utilisateur", "Utilisateur (facultatif)", c.utilisateur) + secret("mot_de_passe", "Mot de passe", c.mot_de_passe_defini)}
    ${champ("intervalle", "Fréquence (minutes, 15 au minimum)", c.intervalle, "", "number")}
  </form>
  <div class="ligne-cases">${Object.entries(DONNEES_EXPORT).map(([k, l]) => `<label><input type="checkbox" data-donnee="${k}"${c.donnees.includes(k) ? " checked" : ""}> ${l}</label>`).join("")}</div>
  <div class="barre-outils"><label><input type="checkbox" data-actif${c.actif ? " checked" : ""}> Activer l'export</label>
    <button data-action="enregistrer">Enregistrer</button><button class="secondaire" data-action="tester">Tester la connexion</button>
    <button class="secondaire" data-action="exporter">Exporter maintenant</button><button class="secondaire" data-action="complet">${t === "victoriametrics" ? "Effacer et tout renvoyer" : "Tout renvoyer"}</button>
    <span class="note" data-msg></span></div>
  ${t === "victoriametrics" ? `<p class="note">Chaque point est envoyé une seule fois, quand il est terminé : le total d'un jour arrive le lendemain, vers 1 h.</p>` : ""}
  <div class="etat-export">${e.dernier ? `Dernier export : ${new Date(e.dernier).toLocaleString("fr-FR")} · ${e.resultat === "ok" ? `<span class="baisse">réussi</span>, ${e.lignes} points depuis le ${dateFr(e.depuis)}` : `<span class="hausse">${esc(e.resultat)}</span>`}` : "Jamais exporté."}</div>
  <h3 class="sous-titre">Métriques présentes <button class="secondaire" data-action="metriques" style="margin-left:8px">Actualiser</button></h3><div data-metriques class="note">—</div></details>`;
}
async function exportsVue(...args) { capteursUI().catch((e) => console.error(e)); mqttUI().catch((e) => console.error(e)); return exportsVueBase(...args); }
async function exportsVueBase() { dessinerExports(await api("api/exports")); }
function dessinerExports(L) {
  const ouverts = [...document.querySelectorAll("[data-export][open]")].map((x) => x.dataset.export);
  $("#x-cartes").innerHTML = Object.keys(EXPORTS).map((t) => carteExport(t, L[t])).join("");
  document.querySelectorAll("[data-export]").forEach((x) => { x.open = ouverts.includes(x.dataset.export); });
  document.querySelectorAll("[data-export]").forEach((carte) => {
    const t = carte.dataset.export, msg = carte.querySelector("[data-msg]");
    const lire = () => {
      const d = Object.fromEntries(new FormData(carte.querySelector("form")));
      d.actif = carte.querySelector("[data-actif]").checked;
      d.donnees = [...carte.querySelectorAll("[data-donnee]")].filter((c) => c.checked).map((c) => c.dataset.donnee);
      if (t === "influxdb" && !("version" in d)) d.version = "1.8";
      return { ...L[t], ...d };
    };
    const sel = carte.querySelector("select[name=version]");
    if (sel) sel.onchange = () => { L[t] = lire(); dessinerExports(L); };  // garde la saisie en cours
    carte.querySelectorAll("[data-action]").forEach((b) => b.onclick = async () => {
      const a = b.dataset.action;
      msg.textContent = "…";
      try {
        if (a === "enregistrer") {
          const r = await api(`api/exports/${t}`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(lire()) });
          msg.textContent = r.erreurs.length ? `Enregistré, mais : ${r.erreurs.join(" ; ")}` : "Enregistré.";
          alertes().catch(() => {});
        } else if (a === "tester") {
          // le test porte sur la saisie affichée : elle est enregistrée d'abord
          await api(`api/exports/${t}`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(lire()) });
          const r = await api(`api/exports/${t}/tester`, { method: "POST" });
          msg.innerHTML = `<span class="${r.ok ? "baisse" : "hausse"}">${esc(r.message)}</span> (configuration enregistrée)`;
        } else if (a === "exporter" || a === "complet") {
          if (a === "complet" && !confirm(t === "victoriametrics" ? "Effacer de VictoriaMetrics les données Linky TIC de ce compteur, puis renvoyer tout l'historique de l'add-on ? L'effacement est définitif : les points plus anciens que l'historique de l'add-on seront perdus." : "Renvoyer tout l'historique ? Les points déjà présents seront remplacés.")) { msg.textContent = ""; return; }
          const r = await api(`api/exports/${t}/exporter`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ complet: a === "complet" }) });
          msg.innerHTML = r.resultat === "ok" ? `<span class="baisse">${r.lignes} points envoyés</span>` : `<span class="hausse">${esc(r.resultat)}</span>`;
          setTimeout(exportsVue, 1500);
          alertes().catch(() => {});
          return;
        } else if (a === "metriques") {
          const r = await api(`api/exports/${t}/metriques`);
          carte.querySelector("[data-metriques]").innerHTML = !r.ok ? `<span class="hausse">${esc(r.message)}</span>`
            : r.metriques.length ? r.metriques.map((m) => `<code>${esc(m)}</code>`).join(" ") : (r.message || "Aucune métrique Linky TIC : rien n'a encore été exporté.");
          msg.textContent = "";
        }
      } catch (e) { msg.textContent = e.message; }
    });
  });
}

/* ------------------------------------------------------------ jours */
let JOURS = [];
async function jours() {
  if (!$("#j-fin").value) {
    $("#j-fin").value = iso(new Date());
    $("#j-debut").value = iso(new Date(Date.now() - 30 * 864e5));
  }
  JOURS = await api(`api/jours?debut=${$("#j-debut").value}&fin=${$("#j-fin").value}`);
  const tot = (k) => JOURS.reduce((s, j) => s + (j[k] || 0), 0);
  const parCouleur = {};
  JOURS.forEach((j) => { if (j.couleur) parCouleur[j.couleur] = (parCouleur[j.couleur] || 0) + 1; });
  $("#j-resume").innerHTML = `<span>Total <b>${nf(tot("total_kwh"), 1)} kWh</b></span>${ETAT?.option === "BASE" ? "" : `<span>HC <b>${nf(tot("hc_kwh"), 1)}</b></span><span>HP <b>${nf(tot("hp_kwh"), 1)}</b></span>`}<span>Coût <b>${eur(tot("cout"))}</b></span>`
    + (horsTempo() ? "" : COUL.map((c) => `<span><i class="puce ${c}"></i>${parCouleur[c] || 0} j ${LIB[c].toLowerCase()}</span>`).join(""));
  barresEmpilees($("#graphe-jours"), JOURS);
  const cell = (j, c, t) => nf(j.detail?.[c]?.[t], 2);
  const T = !horsTempo(), B = ETAT?.option === "BASE";  // Tempo : couleurs ; base : ni HC ni HP
  $("#t-jours").innerHTML = `<thead><tr><th>Jour</th>${T ? "<th>Couleur</th>" : ""}<th>Total kWh</th>${B ? "" : "<th>HC</th><th>HP</th>"}`
    + (T ? COUL.map((c) => `<th class="t-${c.toLowerCase()}">${LIB[c]} HC</th><th class="t-${c.toLowerCase()}">${LIB[c]} HP</th>`).join("") : "")
    + `${B ? "" : "<th>Coût HC</th><th>Coût HP</th>"}<th>Coût</th><th>P max kVA</th><th>à</th></tr></thead><tbody>`
    + JOURS.slice().reverse().map((j) => `<tr><td>${jourFr(j.jour)}${j.complet ? "" : " *"}</td>${T ? `<td>${j.couleur ? `<i class="puce ${j.couleur}"></i>${LIB[j.couleur]}` : "—"}</td>` : ""}`
      + `<td>${nf(j.total_kwh, 2)}</td>${B ? "" : `<td>${nf(j.hc_kwh, 2)}</td><td>${nf(j.hp_kwh, 2)}</td>`}`
      + (T ? COUL.map((c) => `<td>${cell(j, c, "HC")}</td><td>${cell(j, c, "HP")}</td>`).join("") : "")
      + `${B ? "" : `<td>${eur(j.cout_hc)}</td><td>${eur(j.cout_hp)}</td>`}<td><b>${eur(j.cout)}</b></td>`
      + `<td class="${j.pmax_depasse ? "depasse" : ""}">${j.pmax_va ? nf(j.pmax_va / 1000, 2) : "—"}</td><td>${heureFr(j.pmax_heure)}</td></tr>`).join("")
    + "</tbody>";
}
function exporterCsv() {
  const ent = ["jour", "couleur", "total_kwh", "hc_kwh", "hp_kwh", ...COUL.flatMap((c) => [`${c}_HC`, `${c}_HP`]), "cout_hc", "cout_hp", "cout", "pmax_va", "pmax_heure", "complet"];
  const lignes = JOURS.map((j) => ent.map((k) => {
    const m = /^(BLEU|BLANC|ROUGE)_(HC|HP)$/.exec(k);
    const v = m ? j.detail?.[m[1]]?.[m[2]] : j[k];
    return v === null || v === undefined ? "" : String(v).replace(".", ",");
  }).join(";"));
  const blob = new Blob(["﻿" + [ent.join(";"), ...lignes].join("\n")], { type: "text/csv" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = `linky-tic-${$("#j-debut").value}-${$("#j-fin").value}.csv`;
  a.click();
}

/* ------------------------------------------------------------ courbe */
async function courbe() {
  if (!$("#c-jour").value) $("#c-jour").value = iso(new Date(Date.now() - 864e5));
  const r = await api(`api/courbe?jour=${$("#c-jour").value}`);
  const el = $("#graphe-courbe");
  const W = el.clientWidth || 800, H = el.clientHeight || 340, g = 40, b = 22;
  const pts = r.points.map((p) => ({ ...p, w: p.w_ccasn ?? (p.kwh !== null ? p.kwh * 2000 : null), d: new Date(p.debut) }));
  const max = Math.max(500, ...pts.map((p) => p.w || 0));
  const pas = (W - g) / 48;
  const ech = (v) => (v / max) * (H - b - 8);
  const rang = (d) => d.getHours() * 2 + (d.getMinutes() >= 30 ? 1 : 0);
  // Fond grisé des heures creuses : d'après le tarif de chaque demi-heure (index qui a monté), donc les plages réelles
  let s = "";
  const hcRangs = new Set(pts.filter((p) => p.tarif === "HC").map((p) => rang(p.d)));
  if (!pts.length) [...Array(12).keys(), 44, 45, 46, 47].forEach((r) => hcRangs.add(r));
  hcRangs.forEach((r) => { s += `<rect x="${g + r * pas}" y="0" width="${pas}" height="${H - b}" fill="var(--voile)"/>`; });
  for (let k = 0; k <= 4; k++) {
    const v = (max * k) / 4, y = H - b - ech(v);
    s += `<line x1="${g}" x2="${W}" y1="${y}" y2="${y}" stroke="var(--bord)"/><text x="${g - 4}" y="${y + 4}" text-anchor="end">${nf(v, 0)}</text>`;
  }
  for (let h = 0; h <= 24; h += 3) s += `<text x="${g + h * 2 * pas}" y="${H - 6}" text-anchor="middle">${h} h</text>`;
  const textes = {};
  pts.forEach((p, i) => {
    if (p.w === null) return;
    const x = g + rang(p.d) * pas + 1, h = ech(p.w);
    s += `<rect x="${x}" y="${H - b - h}" width="${Math.max(1, pas - 2)}" height="${h}" fill="${p.couleur ? VAR(p.couleur, p.tarif) : "var(--accent)"}" data-bulle="${i}"/>`;
    const fin = new Date(p.d.getTime() + 18e5);
    textes[i] = `<b>${heureFr(p.d)} – ${heureFr(fin)}</b> · ${p.tarif}${p.couleur ? " " + LIB[p.couleur] : ""}<br>${nf(p.w, 0)} W moyens${p.w_ccasn !== null ? " (CCASN)" : ""}<br>${nf(p.kwh, 3)} kWh · ${eur(p.cout)}`;
  });
  el.innerHTML = `<svg viewBox="0 0 ${W} ${H}" preserveAspectRatio="none">${s}</svg>`;
  brancherBulles(el, textes);
  const j = r.jour_detail;
  $("#c-resume").innerHTML = j ? `${nf(j.total_kwh, 2)} kWh · ${eur(j.cout)} · max ${j.pmax_va ? nf(j.pmax_va / 1000, 2) + " kVA à " + heureFr(j.pmax_heure) : "—"}` : "pas de données";
}
$("#jc-telecharger").onclick = async () => {
  const q = new URLSearchParams();
  if ($("#jc-debut").value) q.set("debut", $("#jc-debut").value);
  if ($("#jc-fin").value) q.set("fin", $("#jc-fin").value);
  $("#jc-msg").textContent = "…";
  try {
    const r = await fetch(`api/export/jc144?${q}`);
    if (!r.ok) throw new Error(await r.text());
    const nom = (/filename="([^"]+)"/.exec(r.headers.get("Content-Disposition") || "") || [])[1] || "conso-courbe-30min.csv";
    const a = document.createElement("a");
    a.href = URL.createObjectURL(await r.blob());
    a.download = nom;
    a.click();
    $("#jc-msg").textContent = `${r.headers.get("X-Jours")} jour(s) complet(s) exporté(s) : ${nom}`;
  } catch (e) { $("#jc-msg").textContent = e.message; }
};

function decalerJour(n) {
  const d = new Date($("#c-jour").value + "T12:00:00");
  d.setDate(d.getDate() + n);
  $("#c-jour").value = iso(d);
  courbe();
}

/* ------------------------------------------------------------ puissance */
async function analysePuissance() {
  const [a, r] = await Promise.all([api("api/puissance/analyse"), api("api/reglages")]), el = $("#pu-analyse");
  $("#pu-compteur").value = r.compteur || "auto";
  if (a?.triphase) {
    el.innerHTML = `<h2>⚡ Puissance souscrite${ETAT?.puissance_souscrite_kva ? ` : ${ETAT.puissance_souscrite_kva} kVA` : ""}</h2>
      <p><b>Compteur triphasé : pas de conseil sur la puissance.</b></p>
      <p class="note">Le ZLinky donne la puissance maximale de chaque phase, pas celle des trois ensemble. Les maximums ci-dessous sont ceux d'une seule phase : ne les comparez pas à la puissance souscrite. Vos kWh et vos coûts, eux, comptent bien les trois phases.</p>`;
    return;
  }
  if (!a) { el.innerHTML = `<h2>⚡ Puissance souscrite</h2><p class="note">${texteFigee() ? `⚠️ <b>${texteFigee()}</b>. Sans ses variations, la puissance max ne peut pas être estimée.` : "Pas encore assez de jours, ou puissance souscrite inconnue."}</p>`; return; }
  const tuile = (l, v, s, c = "") => `<div class="tuile ${c}"><div class="l">${l}</div><div class="v">${v}</div><div class="s">${s}</div></div>`;
  const ecart = (v, autre) => v == null ? "" : ` (${v > 0 ? "+" : ""}${eur(v)} par an à ${autre} kVA)`;
  el.innerHTML = `<h2>⚡ Puissance souscrite : ${a.kva} kVA</h2>
    <div class="tuiles">
      ${tuile("Maximum sur un an", `${nf(a.max_va, 0)} VA`, `${nf(a.taux_max, 0)} % · le ${dateFr(a.max_jour)}`, a.taux_max > 100 ? "hausse" : "")}
      ${tuile("95 % des jours sous", `${nf(a.p95_va, 0)} VA`, `sur ${a.jours} jours`)}
      ${tuile("Jours au-dessus de 90 %", a.jours_proches, "proches de la limite")}
      ${tuile("Jours au-dessus de 100 %", a.jours_dessus, "au-delà de la puissance souscrite", a.jours_dessus ? "hausse" : "")}
    </div>
    <p><b>${a.conseil === "garder" ? "✅" : a.conseil === "baisser" ? "💶" : "⚠️"} ${esc(a.texte)}</b></p>
    <p class="note">Abonnement de votre offre${a.inferieur ? ecart(a.ecart_inferieur_an, a.inferieur) : ""}${a.superieur ? ecart(a.ecart_superieur_an, a.superieur) : ""}${a.ecart_inferieur_an == null && a.ecart_superieur_an == null ? " : appliquez votre offre (Budget › Mon offre) pour chiffrer l'écart." : "."}
      Le Linky tolère un léger dépassement ; il coupe si la puissance reste au-delà de la puissance souscrite.</p>
    ${a.dessus.length ? `<p class="note">Jours au-dessus : ${a.dessus.map((d) => `${dateFr(d.jour)} (${nf(d.pmax_va, 0)} VA)`).join(" · ")}</p>` : ""}`;
}

$("#pu-compteur").addEventListener("change", async (ev) => {
  await api("api/reglages", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ compteur: ev.target.value }) })
    .catch((e) => alert(e.message));
  puissance();
});
async function puissance() {
  analysePuissance().catch((e) => { $("#pu-analyse").innerHTML = `<h2>⚡ Puissance souscrite</h2><p class="note">${esc(e.message)}</p>`; });
  const js = await api(`api/jours?debut=${iso(new Date(Date.now() - 60 * 864e5))}`);
  const el = $("#graphe-pmax");
  const W = el.clientWidth || 800, H = el.clientHeight || 260, g = 34, b = 22;
  const souscrite = (ETAT?.puissance_souscrite_kva || 0) * 1000;
  const max = Math.max(souscrite * 1.1, ...js.map((j) => j.pmax_va || 0), 1000);
  const pas = (W - g) / Math.max(1, js.length), lb = pas * 0.7;
  const ech = (v) => (v / max) * (H - b - 8);
  let s = "";
  for (let k = 0; k <= 4; k++) {
    const v = (max * k) / 4, y = H - b - ech(v);
    s += `<line x1="${g}" x2="${W}" y1="${y}" y2="${y}" stroke="var(--bord)"/><text x="${g - 4}" y="${y + 4}" text-anchor="end">${nf(v / 1000, 1)}</text>`;
  }
  const textes = {};
  // Couleur Tempo à l'heure du pic : avant 6 h, c'est encore le jour Tempo de la veille
  const parJour = Object.fromEntries(js.map((j) => [j.jour, j]));
  const couleurPic = (j) => {
    if (!j.pmax_heure) return j.couleur;
    const h = +new Date(j.pmax_heure).toLocaleString("fr-FR", { timeZone: "Europe/Paris", hour: "2-digit", hour12: false }).slice(0, 2);
    if (h >= 6) return j.couleur;
    const veille = new Date(j.jour + "T12:00:00Z"); veille.setUTCDate(veille.getUTCDate() - 1);
    return parJour[veille.toISOString().slice(0, 10)]?.couleur ?? null;
  };
  js.forEach((j, i) => {
    if (!j.pmax_va) return;
    const h = ech(j.pmax_va), x = g + i * pas + (pas - lb) / 2, c = couleurPic(j);
    s += `<rect x="${x}" y="${H - b - h}" width="${lb}" height="${h}" rx="1" fill="${j.pmax_depasse ? "var(--erreur)" : c ? VAR(c, "HP") : "var(--accent)"}" data-bulle="${i}"/>`;
    if (i % 5 === 0) s += `<text x="${x + lb / 2}" y="${H - 6}" text-anchor="middle">${jourFr(j.jour, { day: "2-digit", month: "2-digit" })}</text>`;
    textes[i] = `<b>${jourFr(j.jour, { weekday: "long", day: "numeric", month: "long" })}</b><br>${nf(j.pmax_va, 0)} VA à ${heureFr(j.pmax_heure)}${c ? ` · jour <span class="t-${c.toLowerCase()}">${LIB[c]}</span>` : ""}`;
  });
  if (souscrite) { const y = H - b - ech(souscrite); s += `<line x1="${g}" x2="${W}" y1="${y}" y2="${y}" stroke="var(--erreur)" stroke-dasharray="5 4"/><text x="${W - 4}" y="${y - 4}" text-anchor="end">${nf(souscrite / 1000, 0)} kVA souscrits</text>`; }
  el.innerHTML = `<svg viewBox="0 0 ${W} ${H}" preserveAspectRatio="none">${s}</svg>`;
  brancherBulles(el, textes);
  $("#t-pmax").innerHTML = `<thead><tr><th>Jour</th><th>Puissance max (VA)</th><th>Heure</th><th>Part de la puissance souscrite</th></tr></thead><tbody>`
    + js.slice().reverse().filter((j) => j.pmax_va).map((j) => `<tr><td>${jourFr(j.jour)}</td><td class="${j.pmax_depasse ? "depasse" : ""}">${nf(j.pmax_va, 0)}</td><td>${heureFr(j.pmax_heure)}</td><td>${souscrite ? nf((j.pmax_va / souscrite) * 100, 0) + " %" : "—"}</td></tr>`).join("") + "</tbody>";
}

/* ------------------------------------------------------------ production injectée et rachat */
const PROD = { donnees: null, seule: null, rep: "mois", unite: "kwh" };  // seule : « produit » ou « exporte » quand l'autre série est cachée
function dessinerProduction(el, jours, texte, couleur = "var(--soleil)") {
  const W = el.clientWidth || 800, H = el.clientHeight || 240, g = 38, b = 22, haut = 8;
  const plus = Math.max(0.1, ...jours.map((j) => j.produit || 0)), moins = Math.max(0, ...jours.map((j) => j.exporte || 0));
  // Pas rond (1, 2 ou 5 × 10ⁿ), pour des graduations lisibles même sous 1 kWh
  const brut = (plus + moins) / 5, dix = 10 ** Math.floor(Math.log10(brut)), pasY = [1, 2, 5, 10].find((k) => k * dix >= brut) * dix;
  const kMax = Math.ceil(plus / pasY - 1e-9), kMin = Math.ceil(moins / pasY - 1e-9), dec = Math.max(0, -Math.floor(Math.log10(pasY) + 1e-9));
  const y = (v) => haut + ((kMax * pasY - v) / ((kMax + kMin) * pasY)) * (H - b - haut);
  const pas = (W - g) / Math.max(1, jours.length), lb = pas * 0.7, pasDates = Math.max(1, Math.ceil(38 / pas));
  let s = "";
  for (let k = -kMin; k <= kMax; k++) s += `<line x1="${g}" x2="${W}" y1="${y(k * pasY)}" y2="${y(k * pasY)}" stroke="${k || !kMin ? "var(--bord)" : "var(--doux)"}"/><text x="${g - 4}" y="${y(k * pasY) + 4}" text-anchor="end">${nf(Math.abs(k * pasY), dec)}</text>`;
  const textes = {};
  jours.forEach((j, i) => {
    const x = g + i * pas + (pas - lb) / 2, h = y(0) - y(j.produit || 0), e = y(-(j.exporte || 0)) - y(0);
    if (h > 0) s += `<rect x="${x}" y="${y(0) - h}" width="${lb}" height="${h}" rx="1" fill="${couleur}"/>`;
    if (e > 0) s += `<rect x="${x}" y="${y(0)}" width="${lb}" height="${e}" rx="1" fill="var(--export)"/>`;
    s += `<rect x="${g + i * pas}" y="${haut}" width="${pas}" height="${H - b - haut}" fill="transparent" data-bulle="${i}"/>`;  // toute la colonne réagit : barres trop fines sinon
    if ((jours.length - 1 - i) % pasDates === 0) {
      const bout = i === jours.length - 1 && pas < 38;  // dernière date : calée à droite, sinon coupée sur téléphone
      s += `<text x="${bout ? W : x + lb / 2}" y="${H - 6}" text-anchor="${bout ? "end" : "middle"}">${jourFr(j.jour, { day: "2-digit", month: "2-digit" })}</text>`;
    }
    textes[i] = `<b>${jourFr(j.jour, { weekday: "long", day: "numeric", month: "long" })}</b><br>${texte(j, i)}`;
  });
  el.innerHTML = jours.length ? `<svg viewBox="0 0 ${W} ${H}" preserveAspectRatio="none">${s}</svg>` : "";
  brancherBulles(el, textes);
}
const partiel = (x) => (x.jours_sans_export && x.auto != null ? `<br><b>Export connu sur ${x.jours - x.jours_sans_export} jours seulement</b>` : "");
// Où va la production, et d'où vient l'électricité consommée : deux barres à 100 %
function dessinerRepartition(so) {
  const an = String(new Date().getFullYear()), m = so.mois[so.mois.length - 1];
  const periodes = [{ cle: "mois", nom: "Ce mois", x: m }, ...so.annees.slice().reverse().map((a) => ({ cle: String(a.annee), nom: String(a.annee) === an ? `Année ${an}` : String(a.annee), x: a }))];
  if (!periodes.some((p) => p.cle === PROD.rep)) PROD.rep = "mois";
  choix($("#pr-rep-choix"), periodes, [PROD.rep], (n) => { PROD.rep = n[0]; dessinerRepartition(so); });
  const x = periodes.find((p) => p.cle === PROD.rep).x;
  const barre = (titre, parts) => {
    const t = parts.reduce((s, p) => s + (p.v || 0), 0);
    if (!t) return "";
    return `<div class="partage"><h3>${titre}</h3><div class="partage-barre">${parts.map((p) => `<i style="width:${(100 * p.v) / t}%;background:${p.c}"></i>`).join("")}</div><div class="partage-noms">`
      + parts.map((p) => `<span><i style="background:${p.c}"></i>${p.nom} <b>${nf(p.v, p.v < 100 ? 1 : 0)} kWh</b> · ${nf((100 * p.v) / t, 0)} %</span>`).join("") + "</div></div>";
  };
  $("#pr-repartition").innerHTML = x.auto == null ? "<p class=\"note\">Export inconnu : la répartition ne peut pas être calculée.</p>"
    : barre("Où va votre production", [{ nom: "Consommé chez vous", v: x.auto, c: "var(--soleil)" }, { nom: "Exporté", v: x.exporte, c: "var(--export)" }])
    + (x.reseau == null ? "" : barre("D'où vient votre électricité", [{ nom: "Vos panneaux", v: x.auto, c: "var(--soleil)" }, { nom: "Acheté au réseau", v: x.reseau, c: "var(--reseau-achat)" }]))
    + (partiel(x) ? `<p class="note">${partiel(x).slice(4)} : la répartition ne porte que sur ces jours.</p>` : "");
}
function dessinerAnneesSolaires(so) {
  const n = so.annees.length;
  $("#pr-ans").innerHTML = so.annees.slice().reverse().map((a, i) => {
    const evo = a.avant > 0 ? (100 * (a.produit - a.avant)) / a.avant : null;
    return `<div class="periode" style="--c:${PALETTE[i % PALETTE.length]}"><h3>☀️ ${a.annee}</h3>
      <div class="dates">📅 ${dateFr(a.debut)} → ${dateFr(a.fin)}</div><div class="total">${nf(a.produit, 0)} kWh</div>
      ${evo != null ? `<div class="${evo >= 0 ? "baisse" : "hausse"}">${evo >= 0 ? "↗ +" : "↘ "}${nf(evo, 1)} % <span class="note">vs même période N-1</span></div>` : i < n - 1 ? "<div class=\"note\">pas de comparaison N-1 (données incomplètes)</div>" : ""}
      <div class="detail">${a.auto == null ? "" : `Consommé chez vous ${nf(a.auto, 0)} kWh (${nf(a.taux_auto, 0)} %)<br>Exporté ${nf(a.exporte, 0)} kWh<br>`}${a.euros == null ? "" : `Économie ${eur(a.euros)}${a.jours_sans_prix ? " *" : ""}<br>`}Moyenne : ${nf(a.produit / a.jours, 2)} kWh/jour${partiel(a)}</div></div>`;
  }).join("");
}
function dessinerMoisSolaires(so, p) {
  const euros = !!so && PROD.unite === "eur", M = so ? so.mois : p.mois || [], v = (m) => (so ? (euros ? m.euros : m.produit) : m.kwh);
  $("#pr-compare-titre").textContent = !so ? "Énergie injectée : comparaison par année" : euros ? "Économie : comparaison par année" : "Production : comparaison par année";
  $("#pr-unite").hidden = !so;
  choix($("#pr-unite"), [{ cle: "kwh", nom: "⚡ kWh" }, { cle: "eur", nom: "€ Économie" }], [PROD.unite], (n) => { PROD.unite = n[0]; dessinerMoisSolaires(so, p); });
  const annees = [...new Set(M.map((m) => m.mois.slice(0, 4)))].sort();
  const series = annees.map((a, i) => ({ nom: a, c: PALETTE[(annees.length - 1 - i) % PALETTE.length], valeurs: MOIS.map((_, k) => { const m = M.find((x) => x.mois === `${a}-${String(k + 1).padStart(2, "0")}`); return m ? v(m) : null; }) }));
  barresGroupees($("#pr-compare"), MOIS, series, euros ? { fmt: eur, axe: (x) => `${nf(x, x % 1 ? 1 : 0)} €` } : { fmt: (x) => `${nf(x, x < 100 ? 1 : 0)} kWh`, axe: (x) => nf(x, x % 1 ? 1 : 0) });
  $("#pr-compare-legende").innerHTML = series.map((s) => `<span><i style="background:${s.c}"></i>${s.nom}</span>`).join("");
}
async function production() {
  const p = (PROD.donnees = await api("api/production"));
  montrerProduction(p.disponible);
  const r = p.resume, so = p.solaire && !p.solaire.vide ? p.solaire : null, a = so?.resume;
  const vend = !!(p.contrat?.mise_en_service || p.contrat?.tarifs?.length);  // sans contrat de rachat, pas de revenu à attendre
  const tuile = (l, v, u, s) => `<div class="tuile"><div class="l">${l}</div><div class="v">${v}<small>${u}</small></div><div class="s">${s || ""}</div></div>`;
  const fin = (n) => (n == null ? "—" : nf(n, Math.abs(n) < 10 ? 2 : Math.abs(n) < 100 ? 1 : 0));
  const an = new Date().getFullYear(), pc = (n) => (n == null ? "—" : `${nf(n, 0)} %`);
  const tuiles = [];
  if (so) {
    const exporte = (x) => (x.exporte != null ? `${fin(x.exporte)} kWh exportés` : "");
    tuiles.push(
      tuile("Produit aujourd'hui", fin(a.aujourdhui.produit), "kWh", exporte(a.aujourdhui)),
      tuile("Produit hier", fin(a.hier.produit), "kWh", exporte(a.hier)),
      tuile("Produit ce mois", fin(a.mois.produit), "kWh", exporte(a.mois)),
      tuile("Autoconsommé ce mois", a.mois.taux_auto == null ? "—" : nf(a.mois.taux_auto, 0), "%", a.mois.part_besoins != null ? `${pc(a.mois.part_besoins)} de vos besoins` : ""),
      tuile("Économie ce mois", eur(a.mois.euros), "", a.annee.euros != null ? `${eur(a.annee.euros)} en ${an}` : ""));
  } else if (r) {
    const revenu = (x) => (vend && x.euros != null ? eur(x.euros) : "");
    tuiles.push(
      tuile("Injecté aujourd'hui", nf(r.aujourdhui.kwh, 2), "kWh", revenu(r.aujourdhui)),
      tuile("Injecté hier", nf(r.hier.kwh, 2), "kWh", revenu(r.hier)),
      tuile("Injecté ce mois", nf(r.mois.kwh, 1), "kWh", revenu(r.mois)));
  }
  if (r && (vend || !so)) tuiles.push(tuile(r.annee.contrat ? `Injecté, année de contrat (depuis le ${dateFr(r.annee.debut)})` : `Injecté en ${an}`, nf(r.annee.kwh, 0), "kWh",
    !vend ? "" : r.annee.euros != null ? eur(r.annee.euros) + (r.annee.complet_prix ? "" : " (tarif manquant pour certains jours)") : "tarif de rachat à saisir"));
  if (r && vend) tuiles.push(tuile("Tarif de rachat", r.prix_actuel != null ? nf(r.prix_actuel, 4) : "—", "€/kWh", r.prix_actuel != null ? "en vigueur aujourd'hui" : "à saisir ci-dessous"));
  // Panneaux absents de la page : dire pourquoi, et relire bientôt si ce n'est qu'une attente
  const absents = so || p.solaire?.vide ? "" : {
    attente: "⏳ Connexion à Home Assistant en cours : la production de vos panneaux s'affichera dans un instant.",
    erreur: "⚠️ Home Assistant n'a pas donné la production de vos panneaux : le détail est dans Réglages › Compteur, sous « Journal ». Nouvel essai automatique.",
    aucun: "Panneaux solaires ? Aucun n'est déclaré dans le tableau de bord Énergie de Home Assistant : ajoutez-les, ou indiquez leur compteur en kWh dans l'option <code>entite_production</code>, puis redémarrez l'add-on.",
  }[p.panneaux];
  clearTimeout(PROD.relire);
  if (["attente", "erreur"].includes(p.panneaux)) PROD.relire = setTimeout(() => $("#production").classList.contains("actif") && production().catch(() => {}), 15000);
  $("#pr-tuiles").innerHTML = (absents && (p.disponible || p.panneaux !== "aucun") ? `<p class="note">${absents}</p>` : "") + (!p.disponible
    ? "<p class=\"note\">Aucune production relevée. Indiquez le compteur de vos panneaux (<code>entite_production</code>) et l'index d'injection du Linky (<code>entite_eait</code>) dans la configuration, ou déclarez vos panneaux dans le tableau de bord Énergie de Home Assistant.</p>"
    : (p.solaire?.vide ? `<p class="note">⚠️ Home Assistant n'a pas de statistiques pour <code>${esc(p.solaire.compteurs.join(", "))}</code> : il faut un compteur d'énergie (kWh), pas un capteur de puissance (W).</p>` : "") + tuiles.join(""));
  // Graphique des 30 derniers jours : production au-dessus de zéro, export en dessous ; sans panneaux connus, l'export seul
  $("#pr-titre").textContent = so ? "Production et export, 30 derniers jours" : "Production injectée, 30 derniers jours";
  $("#pr-legende").hidden = !so;
  const jours = (so ? so.jours : (p.jours || []).map((j) => ({ ...j, produit: j.kwh, exporte: null }))).slice(-30);
  const bulle = (j) => (!so ? `${nf(j.kwh, 2)} kWh injectés${vend && j.euros != null ? ` · ${eur(j.euros)}` : ""}`
    : `Production : ${nf(j.produit, 2)} kWh<br>Export : ${nf(j.exporte, 2)} kWh<br>Autoconsommé : ${nf(j.auto, 2)} kWh (${pc(j.taux_auto)})${j.euros != null ? `<br>Économie : ${eur(j.euros)}` : ""}`);
  const tracer = () => {
    const seule = so ? PROD.seule : null;  // une seule série : elle prend toute la hauteur, avec sa propre échelle
    $("#pr-legende").querySelectorAll("button").forEach((x) => x.setAttribute("aria-pressed", String(!seule || seule === x.dataset.serie)));
    dessinerProduction($("#pr-graphe"), !seule ? jours : jours.map((j) => ({ ...j, produit: j[seule], exporte: null })),
      (_, i) => bulle(jours[i]), seule === "exporte" ? "var(--export)" : undefined);
  };
  $("#pr-legende").querySelectorAll("button").forEach((x) => (x.onclick = () => {
    const autre = x.dataset.serie === "produit" ? "exporte" : "produit";
    PROD.seule = PROD.seule === autre ? null : autre;  // la série cliquée est cachée ; un second clic la ramène
    tracer();
  }));
  tracer();
  $("#pr-carte-repartition").hidden = $("#pr-carte-ans").hidden = $("#pr-carte-jours").hidden = !so;
  $("#pr-carte-compare").hidden = !so && !(p.mois || []).length;
  dessinerMoisSolaires(so, p);
  if (so) {
    dessinerRepartition(so);
    dessinerAnneesSolaires(so);
    $("#pr-jours").innerHTML = "<table><thead><tr><th>Jour</th><th>Produit (kWh)</th><th>Exporté (kWh)</th><th>Autoconsommé (kWh)</th><th>Acheté au réseau (kWh)</th><th>Part des besoins</th><th>Économie</th></tr></thead><tbody>"
      + jours.slice().reverse().map((j) => `<tr><td>${jourFr(j.jour, { weekday: "short", day: "numeric", month: "short" })}</td><td>${fin(j.produit)}</td><td>${fin(j.exporte)}</td><td>${fin(j.auto)}</td><td>${fin(j.reseau)}</td><td>${pc(j.part_besoins)}</td><td>${eur(j.euros)}</td></tr>`).join("") + "</tbody></table>";
  }
  // Autoconsommation par période
  $("#pr-auto").hidden = !so;
  if (so) {
    const l = (nom, x) => `<tr><td>${nom}</td><td>${fin(x.produit)}</td><td>${fin(x.exporte)}</td><td>${fin(x.auto)}</td><td>${pc(x.taux_auto)}</td><td>${pc(x.part_besoins)}</td><td>${eur(x.euros)}${x.euros != null && x.jours_sans_prix ? " *" : ""}</td></tr>`;
    const mois = so.mois.slice().reverse();
    $("#pr-auto-table").innerHTML = "<table><thead><tr><th>Période</th><th>Produit (kWh)</th><th>Exporté (kWh)</th><th>Autoconsommé (kWh)</th><th>Taux d'autoconsommation</th><th>Part des besoins</th><th>Économie</th></tr></thead><tbody>"
      + l("Aujourd'hui", a.aujourdhui) + l("Hier", a.hier) + l(`Année ${an}`, a.annee)
      + mois.map((m) => l(jourFr(m.mois + "-01", { month: "long", year: "numeric" }), m)).join("") + "</tbody></table>";
    const notes = [];
    if (!so.export_connu) notes.push("⚠️ Export inconnu : indiquez l'index d'injection du Linky dans <code>entite_eait</code> pour calculer l'autoconsommation.");
    else if (mois.some((m) => m.jours_sans_export)) notes.push("Les jours sans relevé d'export comptent dans la production, pas dans l'autoconsommation.");
    if (mois.some((m) => m.euros != null && m.jours_sans_prix)) notes.push("* Prix ou couleur inconnus pour certains jours : économie partielle.");
    $("#pr-auto-note").innerHTML = notes.join("<br>");
    $("#pr-auto-note").hidden = !notes.length;
  }
  $("#pr-carte-annees").hidden = !vend;
  $("#pr-carte-mois").hidden = !r || (!!so && !vend);  // sans vente, le tableau d'autoconsommation dit déjà l'export
  $("#pr-contrat").open = vend;
  const ligne = (cells) => `<tr>${cells.map((c) => `<td>${c}</td>`).join("")}</tr>`;
  const moy = (x) => (x.kwh && x.euros != null ? nf(x.euros / x.kwh, 4) : "—");
  $("#pr-annees").innerHTML = (p.annees || []).length
    ? `<table><thead><tr><th>Année de contrat</th><th>kWh injectés</th><th>Revenu</th><th>Tarif au début</th><th>€/kWh moyen</th></tr></thead><tbody>`
      + p.annees.slice().reverse().map((a) => ligne([`${dateFr(a.debut)} → ${dateFr(a.fin)}`, nf(a.kwh, 1), eur(a.euros), a.prix != null ? nf(a.prix, 4) : "—", moy(a)])).join("") + "</tbody></table>"
    : "<p class=\"note\">Indiquez la date de mise en service du contrat pour un bilan par année de contrat.</p>";
  $("#pr-mois").innerHTML = (p.mois || []).length
    ? `<table><thead><tr><th>Mois</th><th>kWh injectés</th><th>Revenu</th><th>Jours relevés</th></tr></thead><tbody>`
      + p.mois.slice(-24).reverse().map((m) => ligne([jourFr(m.mois + "-01", { month: "long", year: "numeric" }), nf(m.kwh, 1), eur(m.euros), m.jours])).join("") + "</tbody></table>"
    : "";
  // Contrat
  const f = $("#f-rachat");
  f.mise_en_service.value = p.contrat?.mise_en_service || "";
  rachatLignes(p.contrat?.tarifs || []);
}
function rachatLignes(tarifs) {
  const t = tarifs.length ? tarifs : [{ debut: "", prix: "" }];
  $("#rachat-tarifs").innerHTML = "<tr><th>À partir du</th><th>Tarif (€/kWh)</th><th></th></tr>"
    + t.map((x) => `<tr><td><input type="date" name="debut" value="${esc(x.debut)}"></td><td><input name="prix" inputmode="decimal" value="${x.prix === "" ? "" : esc(String(x.prix).replace(".", ","))}" placeholder="0,1269"></td>`
      + `<td><button type="button" class="danger" data-retirer>Retirer</button></td></tr>`).join("");
  $("#rachat-tarifs").querySelectorAll("[data-retirer]").forEach((b) => (b.onclick = () => { b.closest("tr").remove(); }));
}
const tarifsSaisis = () => [...$("#rachat-tarifs").querySelectorAll("tr")].slice(1).map((tr) => ({ debut: tr.querySelector("[name=debut]").value, prix: tr.querySelector("[name=prix]").value }));
$("#rachat-ajouter").onclick = () => rachatLignes([...tarifsSaisis(), { debut: "", prix: "" }]);
$("#f-rachat").onsubmit = async (ev) => {
  ev.preventDefault();
  try {
    await api("api/production/contrat", { method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ mise_en_service: ev.target.mise_en_service.value || null, tarifs: tarifsSaisis() }) });
    $("#rachat-msg").textContent = "Enregistré.";
    production();
  } catch (e) { $("#rachat-msg").textContent = e.message; }
};

/* ------------------------------------------------------------ étiquette énergie estimée du logement */
async function logement(donnees) {
  const d = donnees || await api("api/logement"), l = d.logement, e = d.etiquette;
  const f = $("#f-logement");
  if (l) {
    for (const k of ["surface", "personnes", "chauffage", "appoint", "eau", "eau_kwh", "a_retirer", "co2_reseau"]) f[k].value = l[k] == null ? "" : typeof l[k] === "number" ? String(l[k]).replace(".", ",") : l[k];
    for (const k of Object.keys(d.energies)) f[`q_${k}`].value = l.quantites[k] == null ? "" : String(l.quantites[k]).replace(".", ",");
    f.climatisation.checked = l.climatisation; f.montagne.checked = l.montagne;
  }
  logementQuantites();
  $("#lg-periode").textContent = d.debut && l ? `du ${dateFr(d.debut)} au ${dateFr(d.fin)}` : "";
  const R = $("#lg-resultat"), D = $("#lg-detail");
  D.hidden = !d.usages;
  if (d.statut === "a_saisir") R.innerHTML = "<p>Décrivez votre logement ci-dessous : surface, chauffage et eau chaude. La note est calculée avec vos 12 derniers mois de consommation.</p>";
  else if (d.statut === "historique") R.innerHTML = `<p>Il faut un an de relevés répartis sur tous les mois : vous avez ${d.jours} jours sur les 365 derniers, ${d.jours_min} sont nécessaires. Vous pouvez importer votre historique EDF ou Enedis (Réglages › Données et sauvegardes).</p>`;
  else if (d.statut === "quantites") R.innerHTML = `<p>Indiquez la quantité annuelle de : <b>${d.manque.map(esc).join(", ")}</b>. Sans elle, la note serait trop bonne.</p>`;
  else {
    const lettres = "ABCDEFG", s = d.seuils.energie;
    const plage = (i) => (i === 0 ? `moins de ${nf(s[0], 0)}` : i === 6 ? `${nf(s[5], 0)} et plus` : `${nf(s[i - 1], 0)} à ${nf(s[i], 0)}`);
    R.innerHTML = `<div class="lg-haut"><div class="lg-echelle" role="img" aria-label="Classe estimée ${e.classe}">`
      + [...lettres].map((x, i) => `<div class="lg-cl lg-${x}${x === e.classe ? " ici" : ""}" style="width:${38 + i * 9}%"><b>${x}</b><span>${plage(i)}</span></div>`).join("")
      + `<div class="note">kWh d'énergie primaire par m² et par an${l.surface <= 40 ? " · barème des petites surfaces" : ""}</div></div>`
      + `<div class="tuiles">`
      + `<div class="tuile"><div class="l">Classe estimée</div><div class="v"><span class="lg-lettre lg-${e.classe}">${e.classe}</span></div><div class="s">${e.classe_climat && e.classe_climat > e.classe_energie ? "à cause du CO₂" : "usages d'un DPE seulement"}</div></div>`
      + `<div class="tuile"><div class="l">Énergie · ${e.classe_energie}</div><div class="v">${nf(e.energie_m2, 0)}<small>kWh/m²</small></div><div class="s">énergie primaire, par an</div></div>`
      + `<div class="tuile"><div class="l">CO₂${e.classe_climat ? ` · ${e.classe_climat}` : ""}</div><div class="v">${e.co2_m2 == null ? "—" : nf(e.co2_m2, 0)}<small>kg/m²</small></div><div class="s">${e.co2_m2 == null ? "CO₂ du réseau de chaleur à saisir" : "par an"}</div></div>`
      + `<div class="tuile"><div class="l">Tout compris · ${d.tout_compris.classe}</div><div class="v">${nf(d.tout_compris.energie_m2, 0)}<small>kWh/m²</small></div><div class="s">avec électroménager, cuisson…</div></div>`
      + `</div></div>`
      + (d.prochain && d.prochain.energie_m2 !== e.energie_m2 ? `<p>📅 Au ${dateFr(d.prochain.le)}, le coefficient de l'électricité passe de ${nf(d.coefficient, 1)} à ${nf(d.prochain.coefficient, 1)} : à consommation égale, vous ${d.prochain.classe === e.classe ? "resteriez en" : "passeriez en"} <b>${d.prochain.classe}</b> (${nf(d.prochain.energie_m2, 0)} kWh/m²).</p>` : "");
  }
  if (!d.usages) return;
  const u = d.usages, noms = { chauffage: "Chauffage électrique", eau: "Eau chaude électrique", froid: "Climatisation", eclairage: "Éclairage", auxiliaires: "Ventilation, pompes", autres: "Autres : électroménager, cuisson…" };
  const elec = ["electrique", "pac"].includes(l.chauffage) || ["electrique", "pac"].includes(l.appoint);
  D.innerHTML = `<h2>Où va votre électricité (estimation)</h2><p class="note">${nf(d.electricite, 0)} kWh mesurés sur un an. Le Linky ne distingue pas les usages : le chauffage est ce que vous consommez en plus d'une journée d'été, l'eau chaude ${l.eau_kwh != null && !d.energies[l.eau] ? "est la valeur que vous avez saisie" : "dépend du nombre d'occupants"}, l'éclairage et la ventilation dépendent de la surface.</p>`
    + `<div class="lg-usages">` + Object.entries(noms).filter(([k]) => u[k] > 0).map(([k, n]) => `<div><span>${n}${k === "autres" ? " <i class=\"note\">(hors note)</i>" : ""}</span><span class="piste"><i style="width:${(100 * u[k]) / Math.max(1, d.electricite)}%"${k === "autres" ? " class=\"hors\"" : ""}></i></span><b>${nf(u[k], 0)} kWh</b></div>`).join("") + "</div>"
    + (d.combustibles.some((c) => c.quantite) ? `<p>Autres énergies : ${d.combustibles.filter((c) => c.quantite).map((c) => `${esc(c.nom)} ${nf(c.quantite, c.quantite % 1 ? 1 : 0)} ${c.unite} (${nf(c.kwh, 0)} kWh)`).join(" · ")}.</p>` : "")
    + ([l.chauffage, l.appoint].includes("petrole") ? "<p>ℹ️ Un vrai DPE ne tient pas compte d'un poêle mobile : il retiendrait le chauffage installé dans le logement, par exemple vos radiateurs électriques, même éteints. Sa lettre peut donc être très différente.</p>" : "")
    + (!elec && d.supplement_hiver > 0.2 * d.electricite ? `<p>💡 Votre électricité augmente de ${nf(d.supplement_hiver, 0)} kWh hors été, sans chauffage électrique déclaré. Avez-vous un appoint électrique ?</p>` : "")
    + (d.annees.length ? `<div class="tableau-defile"><table><thead><tr><th>Année</th><th>Électricité</th><th>dont chauffage</th><th>kWh/m² mesurés</th>${d.annees[0].classe ? "<th>Classe estimée</th>" : ""}</tr></thead><tbody>`
      + d.annees.map((a) => `<tr><td>${a.annee}</td><td>${nf(a.electricite, 0)} kWh</td><td>${nf(a.chauffage, 0)} kWh</td><td>${nf(a.kwh_m2, 1)}</td>${a.classe ? `<td><span class="lg-lettre lg-${a.classe}">${a.classe}</span> ${nf(a.energie_m2, 0)}</td>` : ""}</tr>`).join("")
      + `</tbody></table></div><p class="note">Années calculées avec le logement et le coefficient actuels, pour rester comparables.</p>` : "");
}
function logementQuantites() {  // seules les énergies choisies demandent une quantité
  const f = $("#f-logement"), choix = [f.chauffage.value, f.appoint.value, f.eau.value];
  f.querySelectorAll("[data-q]").forEach((x) => { x.hidden = !choix.includes(x.dataset.q); });
  f.querySelector("[data-eau]").hidden = !["cumulus", "thermodynamique", "solaire"].includes(f.eau.value);
}
$("#f-logement").addEventListener("change", logementQuantites);
$("#f-logement").onsubmit = async (ev) => {
  ev.preventDefault();
  const f = ev.target, v = { quantites: {} };
  for (const k of ["surface", "personnes", "chauffage", "appoint", "eau", "eau_kwh", "a_retirer", "co2_reseau"]) v[k] = f[k].value;
  f.querySelectorAll("[name^=q_]").forEach((x) => { v.quantites[x.name.slice(2)] = x.value; });
  v.climatisation = f.climatisation.checked; v.montagne = f.montagne.checked;
  try { await logement(await api("api/logement", postJson(v))); $("#lg-msg").textContent = "Enregistré."; $("#lg-resultat").scrollIntoView({ behavior: "smooth", block: "center" }); }
  catch (e) { $("#lg-msg").textContent = e.message; }
};

/* ------------------------------------------------------------ prix */
async function prix() {
  contratUI().catch((e) => console.error(e));
  const B = ETAT?.option === "BASE";
  document.querySelectorAll("#f-prix tr[data-c]").forEach((tr) => { tr.hidden = horsTempo() && tr.dataset.c !== "BLEU"; });
  document.querySelectorAll("#f-prix .col-hc").forEach((e) => { e.hidden = B; });
  $("#prix-lib-bleu").textContent = horsTempo() ? (B ? "Base" : "Prix") : "Bleu";
  $("#prix-lib-bleu").className = horsTempo() ? "" : "t-bleu";
  $("#prix-lib-hp").textContent = B ? "Prix du kWh" : "Heures pleines";
  const grilles = await api("api/prix");
  $("#l-prix").innerHTML = grilles.length
    ? `<table><thead><tr><th>À partir du</th>${SERIES_AFF().map(([c, t]) => `<th class="t-${c.toLowerCase()}">${serie(c, t)}</th>`).join("")}<th>Abonnement</th><th></th></tr></thead><tbody>`
      + grilles.map((g) => `<tr><td>${g.debut === "2000-01-01" ? "toujours (grille initiale)" : jourFr(g.debut, { day: "numeric", month: "long", year: "numeric" })}</td>`
        + SERIES_AFF().map(([c, t]) => `<td>${g.prix ? nf(g.prix[c][t], 4) : "—"}</td>`).join("")
        + `<td>${g.abonnement != null ? eur(g.abonnement) + "/mois" : "—"}</td>`
        + `<td><button class="secondaire admin" data-copier="${g.debut}">Reprendre</button> <button class="danger admin" data-suppr="${g.debut}">Supprimer</button></td></tr>`).join("") + "</tbody></table>"
    : "<p class=\"note\">Aucune grille : les coûts ne sont pas calculés.</p>";
  $("#l-prix").querySelectorAll("[data-suppr]").forEach((b) => b.onclick = async () => {
    if (!confirm(`Supprimer la grille du ${b.dataset.suppr} (prix et abonnement) ? Les coûts seront recalculés.`)) return;
    await api(`api/prix/${b.dataset.suppr}`, { method: "DELETE" });
    prix();
  });
  $("#l-prix").querySelectorAll("[data-copier]").forEach((b) => b.onclick = () => {
    const g = grilles.find((x) => x.debut === b.dataset.copier);
    $("#f-prix [name=mode][value=ttc]").checked = true; modePrix();
    for (const c of COUL) for (const t of ["HC", "HP"]) $(`[name=${c}-${t}]`).value = g.prix ? String(g.prix[c][t] ?? "").replace(".", ",") : "";
    $("#f-prix [name=abonnement]").value = g.abonnement != null ? String(g.abonnement).replace(".", ",") : "";
  });
}
function modePrix() {
  const ht = $("#f-prix [name=mode]:checked").value === "ht";
  $("#prix-cta").hidden = !ht;
  $("#prix-mode-note").textContent = ht
    ? "Prix HT en €/kWh et abonnement HT par mois, tels qu'imprimés sur la facture. L'add-on y ajoute l'accise et la TVA en vigueur "
      + "à la date de début (Par mois → Taux de taxes), et à l'abonnement la CTA mensuelle (Contribution Tarifaire d'Acheminement, "
      + "environ 1,30 € HT/mois en 6 kVA ; laissez vide si vous ne la connaissez pas)."
    : "Prix TTC en €/kWh et abonnement TTC par mois, comme sur la grille tarifaire du fournisseur.";
}
$("#f-prix").querySelectorAll("[name=mode]").forEach((r) => r.onchange = modePrix);
$("#f-prix").addEventListener("submit", async (ev) => {
  ev.preventDefault();
  const f = new FormData(ev.target);
  const corps = { debut: f.get("debut"), ht: f.get("mode") === "ht", abonnement: f.get("abonnement"), cta: f.get("cta"), prix: {} };
  for (const c of COUL) { corps.prix[c] = {}; for (const t of ["HC", "HP"]) corps.prix[c][t] = f.get(`${c}-${t}`); }
  try {
    const r = await api("api/prix", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(corps) });
    const ttc = corps.ht && r.prix ? " Prix TTC retenus : " + SERIES_AFF().map(([c, t]) => `${serie(c, t)} ${nf(r.prix[c][t], 4)}`).join(", ") + "." : "";
    const abo = corps.ht && r.abonnement != null ? ` Abonnement TTC : ${eur(r.abonnement)}/mois.` : "";
    $("#prix-msg").textContent = "Enregistrée : recalcul des coûts en cours." + ttc + abo;
    prix();
  } catch (e) { $("#prix-msg").textContent = e.message; }
});

/* ------------------------------------------------------------ état */
/* ------------------------------------------------------------ mot de passe de l'interface */
async function accesUI() {
  const a = await api("api/acces"), f = $("#f-acces");
  $("#ac-etat").textContent = a.actif ? "Mot de passe actif" : "Sans mot de passe";
  $("#ac-actuel").hidden = !a.actif || a.home_assistant;
  f.nouveau.minLength = a.minimum;
  $("#ac-retirer").hidden = !a.actif;
  $("#ac-quitter").hidden = !a.actif || a.home_assistant;
  $("#ac-ha").hidden = !a.home_assistant;
  $("#ac-oubli").hidden = !a.actif;
  $("#ac-oubli").innerHTML = a.home_assistant ? "Mot de passe oublié ? Choisissez-en un autre ici, depuis Home Assistant."
    : `Mot de passe oublié ? Supprimez le fichier <code>${esc(a.fichier)}</code>, puis redémarrez Linky TIC.`;
}
async function accesEnregistrer(nouveau) {
  const f = $("#f-acces"), s = $("#ac-statut");
  try {
    const r = await api("api/acces", postJson({ actuel: f.actuel.value, nouveau }));
    f.reset();
    s.textContent = r.actif ? "Mot de passe enregistré. Les autres navigateurs devront se connecter. Avec les capteurs YAML, recopiez leur texte (Réglages › Exports) : il contient maintenant une clé de lecture."
      : "Mot de passe retiré : l'interface est ouverte à tout votre réseau.";
    await accesUI();
  } catch (e) { s.textContent = e.message; }
}
$("#f-acces").addEventListener("submit", (ev) => {
  ev.preventDefault();
  const f = ev.target;
  if (f.nouveau.value !== f.confirmation.value) { $("#ac-statut").textContent = "Les deux mots de passe sont différents."; return; }
  accesEnregistrer(f.nouveau.value);
});
$("#ac-retirer").addEventListener("click", () => { if (confirm("Retirer le mot de passe ? Tout votre réseau pourra ouvrir l'interface.")) accesEnregistrer(""); });
$("#ac-quitter").addEventListener("click", async () => { await api("api/deconnexion", postJson({})); location.reload(); });
async function notifUI() {
  const c = await api("api/notifications"), f = $("#f-notif");
  f.service.value = c.service; f.seuil_puissance.value = c.seuil_puissance; f.actif.checked = c.actif;
  $("#nt-alertes").innerHTML = Object.entries(c.libelles).map(([k, l]) =>
    `<label><input type="checkbox" name="al_${k}" ${c.alertes[k] ? "checked" : ""}> ${esc(l)}</label>`).join("");
  $("#nt-etat").textContent = c.actif ? "Actives" : "Inactives";
  $("#nt-statut").innerHTML = c.envoyees.length ? `Dernières envoyées : ${c.envoyees.slice().reverse().map(esc).join(" · ")}` : "Aucune notification envoyée pour l'instant.";
  api("api/notifications/services").then((l) => { $("#nt-services").innerHTML = l.map((s) => `<option value="${esc(s)}">`).join(""); }).catch(() => {});
}
function lireNotif() {
  const f = $("#f-notif"), alertes = {};
  f.querySelectorAll("input[name^=al_]").forEach((i) => { alertes[i.name.slice(3)] = i.checked; });
  return { service: f.service.value, seuil_puissance: f.seuil_puissance.value, actif: f.actif.checked, alertes };
}
$("#nt-enregistrer").onclick = async () => {
  try { await api("api/notifications", postJson(lireNotif())); await notifUI(); $("#nt-statut").insertAdjacentHTML("afterbegin", "Enregistré.<br>"); }
  catch (e) { $("#nt-statut").textContent = e.message; }
};
$("#nt-tester").onclick = async () => {
  await api("api/notifications", postJson(lireNotif()));
  const r = await api("api/notifications/tester", { method: "POST" });
  $("#nt-statut").textContent = r.message;
};

// Numéro de compteur caché sur cette page (captures d'écran) : le factice des journaux, le vrai à la demande
let PRM_VISIBLE = false;
const texteprm = (s) => (!ETAT.prm || !ETAT.prm_factice ? s : PRM_VISIBLE ? s.replaceAll(ETAT.prm_factice, ETAT.prm) : s.replaceAll(ETAT.prm, ETAT.prm_factice));
const boutonPrm = () => ` <button type="button" class="voir-prm" title="${PRM_VISIBLE ? "Remettre le numéro factice" : "Le numéro affiché est factice, pour partager cette page sans risque"}">${PRM_VISIBLE ? "Cacher" : "Afficher le vrai"}</button>`;
document.addEventListener("click", (ev) => {
  if (!ev.target.closest?.(".voir-prm")) return;
  PRM_VISIBLE = !PRM_VISIBLE;
  etat().catch((err) => console.error(err));
});
async function etat() {
  accesUI().catch((e) => console.error(e));
  notifUI().catch((e) => console.error(e));
  if (!ETAT?.lecture_seule) totauxCorriges().catch((e) => console.error(e));
  await chargerEtat();
  const e = ETAT, ligne = (l, v) => `<div><span>${l}</span><span>${v ?? "—"}</span></div>`;
  const s = e.stge || {};
  $("#e-compteur").innerHTML = [
    ligne("Source du ZLinky", e.source === "mqtt"
      ? `Zigbee2MQTT (MQTT) · ${e.source_etat?.connecte ? "broker connecté" : `<b>broker injoignable</b>${e.source_etat?.erreur ? ` : ${esc(e.source_etat.erreur)}` : ""}`}`
      : "Entités de Home Assistant"),
    ligne("TIC (ZLinky)", e.tic_en_ligne ? "✅ en ligne" : e.tic_probleme ? `⚠️ <b>${PROBLEME_TIC[e.tic_probleme][0]}</b> <small>${PROBLEME_TIC[e.tic_probleme][2]}</small>` : `⚠️ <b>hors ligne</b>${e.tic_derniere ? ` depuis le ${new Date(e.tic_derniere).toLocaleString("fr-FR")}` : ""}`),
    ...(e.firmware ? [ligne("Firmware du ZLinky", `v${e.firmware.installe} (${texteFirmware(e.firmware)})`)] : []),
    ligne("Dernière valeur reçue", e.tic_derniere ? new Date(e.tic_derniere).toLocaleString("fr-FR") : "—"),
    ligne("PRM", e.prm ? esc(texteprm(e.prm)) + boutonPrm() : null), ligne("Option (NGTF)", e.ngtf), ligne("Tarif en cours (LTARF)", e.ltarf ? `${libelleTarif() ? `${libelleTarif().long} · ` : ""}${esc(e.ltarf.trim())}` : null),
    ligne("Puissance souscrite", `${nf(e.puissance_souscrite_kva, 0)} kVA`), ligne("Puissance instantanée", `${nf(e.sinsts_va, 0)} VA${texteFigee() ? `<br>⚠️ <b>${texteFigee()}</b>` : ""}`),
    ligne("Puissance max du jour", `${nf(e.smaxsn_va, 0)} VA`), ligne("Dernier point de courbe", `${nf(e.ccasn_w, 0)} W`),
    ligne("Index total (EAST)", `${nf(e.east, 3)} kWh`),
    ...Object.entries(e.index || {}).map(([k, v]) => ligne(k.toUpperCase(), `${nf(v, 3)} kWh`)),
    ligne("Taux de charge", e.taux_charge != null ? `${nf(e.taux_charge, 0)} % de la puissance souscrite` : "—"),
    ...(e.eait != null ? [ligne("Index injection (EAIT)", `${nf(e.eait, 3)} kWh`)] : []),
    ligne("STGE : index fournisseur", s.index_fournisseur), ligne("STGE : mode", e.stge ? (s.mode_standard ? "standard" : "historique") : null),
    ligne("STGE : pointe mobile", s.pointe_mobile == null ? "—" : /TEMPO/i.test(e.ngtf || "")
      ? `PM${s.pointe_mobile} · préavis ${s.preavis_pointe_mobile} <small>(en Tempo, le compteur y reporte la couleur : 0 bleu, 1 blanc, 2 rouge ; préavis = demain)</small>`
      : `PM${s.pointe_mobile} · préavis ${s.preavis_pointe_mobile}`),
    ligne("STGE : organe de coupure", s.organe_coupure), ligne("STGE : dépassement de puissance", e.stge ? (s.depassement_puissance ? "oui" : "non") : null),
  ].join("");
  medUI(e.historique_med);
  const r = e.releves || {};
  $("#e-base").innerHTML = [
    ...(e.taille_base ? [
      ligne("Taille de la base", `${nf(e.taille_base.octets / 1048576, 1)} Mo`),
      ligne("Croissance", `${e.taille_base.releves_30_jours.toLocaleString("fr-FR")} relevés sur 30 jours`),
      ligne("Plus grosses tables", e.taille_base.tables.slice(0, 3).map((t) => `${esc(t.nom)} ${nf(t.octets / 1048576, 1)} Mo`).join(" · ")),
    ] : []),
    ligne("Jours calculés", r.jours), ...Object.entries(r).filter(([k]) => k !== "jours").map(([k, v]) => ligne(`Relevés ${k}`, v.toLocaleString("fr-FR"))),
    ligne("Import initial", e.import_initial ? new Date(e.import_initial.le).toLocaleString("fr-FR") : "pas encore"),
    ligne("Statistiques Énergie jusqu'au", e.statistiques_jusqua ? new Date(e.statistiques_jusqua).toLocaleString("fr-FR") : "—"),
    ligne("Home Assistant", e.ha_connecte ? "connecté" : "déconnecté"), ligne("Version", `${e.version} (${texteMaj(e.maj)})`),
  ].join("");
  try {
    const m = await api("api/capteur");
    const a = { ...m.attributs };
    delete a.curves;
    $("#e-capteur").innerHTML = `<p><code>${esc(texteprm(m.entite))}</code> = <b>${m.etat} kWh</b> (lu par la carte content-card-linky-new)</p><pre>${esc(texteprm(JSON.stringify(a, null, 1)))}</pre>`;
  } catch (err) { $("#e-capteur").textContent = err.message; }
  sauvegardesUI().catch((err) => console.error(err));
  $("#e-journal").innerHTML = (e.journal || []).map((l) => `<div class="${l.niveau}">${new Date(l.instant).toLocaleString("fr-FR")} · ${esc(texteprm(l.message))}${e.prm_factice && l.message.includes(e.prm_factice) ? boutonPrm() : ""}</div>`).join("");
}
/* Contrat HC/HP : heures creuses à appliquer à la courbe EDF, à vérifier avant l'import */
async function edfHeuresCreuses() {
  const h = await api("api/import/edf/heures-creuses"), f = $("#f-edf-hc");
  $("#edf-hc").hidden = !h.utiles;
  if (!h.utiles) return;
  for (const k of ["plages", "avant", "change_le"]) f.elements[k].value = h[k] || "";
  $("#edf-hc-aide").textContent = h.detectees ? `Lues sur votre compteur : ${h.detectees}. À vérifier sur votre facture.` : "Indiquées sur votre facture";
  $("#edf-hc-refaire").hidden = !h.a_refaire;
}
$("#f-edf-hc").onsubmit = (ev) => { ev.preventDefault(); $("#edf-importer").click(); };
$("#edf-fichiers").closest("details").addEventListener("toggle", (ev) => { if (ev.target.open) edfHeuresCreuses().catch((err) => { $("#edf-msg").textContent = err.message; }); });
$("#edf-importer").onclick = async () => {
  const f = $("#edf-fichiers").files;
  if (!f.length) { $("#edf-msg").textContent = "Choisissez l'archive .zip (ou ses fichiers CSV)."; return; }
  const corps = new FormData();
  if (!$("#edf-hc").hidden) for (const k of ["plages", "avant", "change_le"]) corps.append(k, $("#f-edf-hc").elements[k].value);
  [...f].forEach((x) => corps.append("fichiers", x, x.name));
  $("#edf-msg").textContent = "Lecture…";
  try {
    const r = await api("api/import/edf", { method: "POST", body: corps });
    const c = r.couleurs || {}, hc = r.heures_creuses;
    $("#edf-hc-refaire").hidden = true;
    $("#edf-msg").textContent = "Importé : recalcul de l'historique en cours (quelques minutes).";
    $("#edf-rapport").innerHTML = `<div class="grille-infos">
      <div><span>Courbe à la demi-heure</span><span>${r.courbe ? `${dateFr(r.courbe[0])} → ${dateFr(r.courbe[1])}` : "absente"}</span></div>
      <div><span>Index EDF</span><span>${r.index ? `${dateFr(r.index[0])} → ${dateFr(r.index[1])}` : "absents"}</span></div>
      <div><span>Jours sans courbe (index au kWh)</span><span>${r.jours_index_seuls}</span></div>
      ${hc ? `<div><span>Heures creuses appliquées</span><span>${esc(hc.plages)}${hc.change_le ? ` depuis le ${dateFr(hc.change_le)}, ${esc(hc.avant)} avant` : ""}</span></div>` : ""}
      <div><span>Couleurs déduites</span><span>${c.BLEU || 0} bleus, ${c.BLANC || 0} blancs, ${c.ROUGE || 0} rouges</span></div>
      <div><span>Relevés créés</span><span>${r.releves.toLocaleString("fr-FR")}</span></div>
      <div><span>Raccord au ZLinky</span><span>${r.raccord ? new Date(r.raccord).toLocaleString("fr-FR") : "aucun relevé ZLinky"}</span></div>
      <div><span>Demi-heures écartées</span><span>${r.ecartees.apres_releves_reels} après le raccord, ${r.ecartees.sans_couleur} sans couleur</span></div>
      ${r.trous_combles ? `<div><span>Trous de la courbe comblés</span><span>${r.trous_combles} demi-heures</span></div>` : ""}
    </div><p><button class="secondaire" id="edf-controle">Contrôler avec ma-conso-quotidienne</button> <span class="note" id="edf-controle-msg"></span></p>`;
    $("#edf-controle").onclick = async () => {
      const k = await api("api/import/edf/controle");
      $("#edf-controle-msg").textContent = k.en_cours ? "Recalcul encore en cours : réessayez dans un moment."
        : k.jours ? `${k.jours} jours comparés : écart moyen ${nf(k.ecart_moyen, 2)} kWh, maximum ${nf(k.ecart_max, 2)} kWh (le fichier EDF est arrondi au kWh).`
        : "Fichier ma-conso-quotidienne absent de l'import.";
    };
  } catch (e) { $("#edf-msg").textContent = e.message; }
};
$("#enedis-importer").onclick = async () => {
  const f = $("#enedis-fichiers").files;
  if (!f.length) { $("#enedis-msg").textContent = "Choisissez le fichier .xlsx (ou .csv) téléchargé sur le site d'Enedis."; return; }
  const corps = new FormData();
  [...f].forEach((x) => corps.append("fichiers", x, x.name));
  $("#enedis-msg").textContent = "Lecture…";
  try {
    const r = await api("api/import/enedis", { method: "POST", body: corps });
    $("#enedis-msg").textContent = "Importé : recalcul de l'historique en cours.";
    const bloc = (titre, g) => (g ? `<div><span>${titre}</span><span>${g.du ? `${dateFr(g.du)} → ${dateFr(g.au)}` : "—"} · ${g.jours_repris} jour(s) repris sur ${g.jours_fichier}${g.raccord ? ` · raccord au ${new Date(g.raccord).toLocaleDateString("fr-FR")}` : ""}</span></div>` : "");
    $("#enedis-rapport").innerHTML = `<div class="grille-infos">${bloc("Consommation", r.consommation)}${bloc("Production injectée", r.production)}
      <div><span>Fichiers lus</span><span>${r.fichiers.map(esc).join(", ") || "—"}</span></div></div>`
      + (r.avertissements.length ? `<ul class="note">${r.avertissements.map((a) => `<li>${esc(a)}</li>`).join("")}</ul>` : "");
  } catch (e) { $("#enedis-msg").textContent = e.message; }
};
// Totaux journaliers de MyElectricalData : fichier de sa base, ou années collées
function medUI(m) {
  $("#med-retrait").hidden = !m;
  const choix = $("#med-annee").value, annees = Object.entries((m && m.annees) || {}).reverse();
  $("#med-annee").innerHTML = `<option value="">Toutes les années importées</option>` +
    annees.map(([a, n]) => `<option value="${a}">${a} (${n} jour${n > 1 ? "s" : ""})</option>`).join("");
  $("#med-annee").value = annees.some(([a]) => a === choix) ? choix : ""; // la page se rafraîchit : garder le choix en cours
  $("#med-msg").textContent = m ? `${m.jours.toLocaleString("fr-FR")} jours enregistrés, du ${dateFr(m.du)} au ${dateFr(m.au)}` : "";
}
$("#med-importer").onclick = async () => {
  const texte = $("#med-texte").value.trim(), f = $("#med-fichier").files[0];
  if (!texte && !f) { $("#med-msg").textContent = "Choisissez le fichier de MyElectricalData, ou collez une année."; return; }
  if (texte && f) { $("#med-msg").textContent = "Choisissez un fichier ou collez une année, pas les deux."; return; }
  const corps = new FormData();
  if (f) corps.append("fichier", f, f.name);
  $("#med-importer").disabled = true;
  $("#med-msg").textContent = "Lecture…";
  try {
    const r = await api("api/import/med", f ? { method: "POST", body: corps } : { method: "POST", headers: { "Content-Type": "text/plain" }, body: texte });
    $("#med-texte").value = $("#med-fichier").value = "";
    const n = (v) => v.toLocaleString("fr-FR"), manque = r.ecart_kwh > 0 ? "de moins" : "de plus";
    $("#med-rapport").innerHTML = `<div class="grille-infos">
      <div><span>Période lue</span><span>${dateFr(r.du)} → ${dateFr(r.au)} · ${n(r.jours_lus)} jour(s)</span></div>
      <div><span>Jours remplis</span><span>${n(r.jours_repris)}${r.repartition ? "" : " · total seulement"}</span></div>
      <div><span>Jours déjà mesurés</span><span>${n(r.jours_mesures)}, non modifiés</span></div>
      ${r.jours_compares ? `<div><span>Écart sur ces jours</span><span>${Math.abs(r.ecart_kwh) < 1 ? "aucun" : `Linky TIC compte ${nf(Math.abs(r.ecart_kwh), 1)} kWh ${manque}, ${n(r.jours_ecart)} jour(s) à plus de 1 kWh`}</span></div>` : ""}
      ${r.ecartes ? `<div><span>Jours écartés</span><span>${n(r.ecartes)}, vides ou impossibles</span></div>` : ""}
      ${r.repartition && r.sans_prix ? `<div><span>Jours sans coût</span><span>${n(r.sans_prix)}, aucun prix à cette date</span></div>` : ""}</div>`;
    await etat();
  } catch (e) { $("#med-msg").textContent = e.message; } finally { $("#med-importer").disabled = false; }
};
$("#med-retirer").onclick = async () => {
  const a = $("#med-annee").value;
  if (!confirm(`Retirer ${a ? `l'année ${a} importée` : "tout l'historique importé"} de MyElectricalData ? Vos jours mesurés ne changent pas.`)) return;
  try {
    await api(`api/import/med${a ? `?annee=${a}` : ""}`, { method: "DELETE" });
    $("#med-rapport").innerHTML = "";
    await etat();
  } catch (e) { $("#med-msg").textContent = e.message; }
};
$("#e-import").onclick = async () => {
  if (!confirm("Relire tout l'historique de Home Assistant ? Les relevés déjà en base sont conservés.")) return;
  try { await api("api/import", { method: "POST" }); } catch (e) { alert(e.message); }
  etat();
};

/* ------------------------------------------------------------ appareils suivis par Home Assistant */
const AP = { donnees: null, id: null, unite: localStorage.getItem("lt-ap-unite") || "kwh", pas: null, mois: null, mode: localStorage.getItem("lt-ap-mode"), demande: 0,
  libre: null, dates: false };  // période libre : son compteur, et l'affichage entre deux dates demandé à sa place
const OFFRES_AP = { TEMPO: "Tempo", HC_HP: "HC/HP", BASE: "Base" };  // seule celle du compteur est chiffrée
const kwhAp = (v) => nf(v, v > 0 && v < 0.1 ? 3 : 2);  // une petite lampe ne s'affiche pas à zéro
const eurAp = (v) => (v > 0 && v < 0.005 ? "< 0,01 €" : eur(v));
const ESTIME = "Estimé d'après la puissance : le compteur de l'appareil est resté à 0.";
const approx = (a) => (a.estime ? `<span title="${ESTIME}">≈ </span>` : "");
const etatAppareil = (a) => (a.joignable === false ? "⚠️ Ne répond pas"
  : [a.joignable ? "✅ Connecté" : "État inconnu", a.allume === true ? "allumé" : a.allume === false ? "éteint" : "", a.watts !== null && a.watts !== undefined ? `${nf(a.watts, a.watts > 0 && a.watts < 10 ? 1 : 0)} W en ce moment` : ""].filter(Boolean).join(" · "));
// kWh et coût en heures creuses puis pleines (rien en Base, à tarif unique), et coût total
const aConsomme = (a) => a.total_kwh >= (a.estime ? 0.001 : 0.005) || a.ecarte_kwh > 0;
const deuxTarifs = (offre) => offre !== "BASE";
// Tempo : coût de chaque couleur sous le total ; absent des bilans archivés avant la bêta 25
const COULEURS_AP = ["BLEU", "BLANC", "ROUGE"];
const couleursAp = (a, k) => COULEURS_AP.filter((c) => a.couleurs?.[c]?.[k] > 0);
const coutsCouleur = (a, k, c, offre) => {
  const l = offre === "TEMPO" ? couleursAp(a, k) : [];
  const detail = l.map((x) => `<span title="${LIB[x]} : ${kwhAp(a.couleurs[x][k])} kWh"><i class="puce ${x}"></i>${eurAp(a.couleurs[x][c])}</span>`).join("");
  return (l.length === 1 ? "" : `<span class="ap-cout">${eurAp(a[c])}</span>`) + (detail ? `<span class="ap-cout ap-couleurs">${detail}</span>` : "");
};
const cellulesTarifs = (a, offre) => (deuxTarifs(offre) ? [["hc_kwh", "hc_cout"], ["hp_kwh", "hp_cout"]].map(([k, c]) => `<td>${kwhAp(a[k])} kWh${coutsCouleur(a, k, c, offre)}</td>`).join("") : "") + `<td><b>${eurAp(a.cout)}</b></td>`;
const entetesTarifs = (offre) => (deuxTarifs(offre) ? "<th>Heures creuses</th><th>Heures pleines</th>" : "") + `<th>Coût<br><small>${OFFRES_AP[offre]}</small></th>`;
const bulleCout = (a, offre) => `${eurAp(a.cout)}${deuxTarifs(offre) && a.hc_kwh && a.hp_kwh ? ` (HC ${eurAp(a.hc_cout)} · HP ${eurAp(a.hp_cout)})` : ""}`;
// Bilans archivés par les bêtas 19 et 20 : trois offres, dont on garde celle du compteur
const bilanSimple = (a, offre) => (a.couts ? { ...a, cout: a.couts[offre], hc_cout: a.par_tarif?.[offre]?.HC.cout ?? null, hp_cout: a.par_tarif?.[offre]?.HP.cout ?? null } : a);
const noteEcarte = (v) => (v ? `${nf(v, 1)} kWh écartés : plus que toute la maison en une heure, c'est un faux saut du compteur.` : "");

/* Compteur : part d'une date choisie, remis à zéro à la demande ou tous les ans ; rien n'est effacé dans Home Assistant */
const dateHeureFr = (s) => { const d = new Date(s), h = d.getHours(); return dateFr(iso(d)) + (h ? ` à ${h} h` : ""); };
function dernierContrat() {  // dernier anniversaire du contrat (Consommation › Années), sinon le 1er janvier
  const [j, m] = CONSO.debut.split("/").map(Number), d = new Date(new Date().getFullYear(), m - 1, j);
  if (d > new Date()) d.setFullYear(d.getFullYear() - 1);
  return d;
}
function dessinerCompteur(c) {
  const on = AP.mode === "compteur", f = $("#f-ap-compteur").elements;
  document.querySelectorAll("#ap-mode button").forEach((b) => { b.classList.toggle("actif", b.dataset.mode === AP.mode); b.setAttribute("aria-pressed", String(b.dataset.mode === AP.mode)); });
  const annee = AP.mode === "annee" && c;
  $("#ap-compteur").hidden = !on; $("#ap-dates").hidden = AP.mode !== "periode";
  $("#ap-annee").hidden = !annee;
  if (annee) $("#ap-annee").innerHTML = `<b>Du 1er janvier au 31 décembre ${new Date(c.depuis).getFullYear()}</b> · remise à zéro automatique le ${dateHeureFr(c.prochaine)}`;
  $("#ap-zero").hidden = AP.mode === "annee" || (on && !c);
  $("#ap-sql").hidden = !c;
  if (!c) fermerSauvegarde();
  $("#ap-archives").hidden = !c?.periodes.length;
  if (c?.periodes.length) dessinerArchives($("#ap-archives"), c.periodes);
  dessinerLibre(AP.mode === "periode" ? c : null);
  if (on) dessinerReglages(c, f);
}
/* Période libre : entre deux dates, ou depuis sa propre remise à zéro */
function dessinerLibre(c) {
  const el = $("#ap-libre"), lien = (id, texte, admin) => `<button type="button" class="ap-lien${admin ? " admin" : ""}" id="${id}">${texte}</button>`;
  el.hidden = AP.mode !== "periode" || !AP.libre;
  if (el.hidden) return;
  el.innerHTML = c ? `<b>Compté depuis le ${dateHeureFr(c.depuis)}</b> · choisissez des dates pour revoir l'historique${c.periodes.length ? "" : ` · ${lien("ap-annuler", "Annuler la remise à zéro", true)}`}`
    : `Entre deux dates · ${lien("ap-reprendre", `Revenir au compteur du ${dateHeureFr(AP.libre.depuis)}`)}`;
}
function dessinerReglages(c, f) {
  $("#ap-depuis").innerHTML = c
    ? `<b>Compté depuis le ${dateHeureFr(c.depuis)}</b>${c.prochaine ? ` · prochaine remise à zéro le ${dateHeureFr(c.prochaine)}` : ""}`
    : ETAT?.lecture_seule ? "Aucun compteur n'est réglé : un administrateur de Home Assistant peut le faire ici."
    : "Choisissez la date de départ : l'add-on additionne ensuite les kWh et le coût de chaque appareil, jusqu'à la prochaine remise à zéro.";
  f.depuis.value = c ? c.prevue || iso(new Date(c.depuis)) : iso(dernierContrat());
  f.chaque_annee.checked = c ? !!c.annuel : true;
  f.annuel.value = c?.annuel || CONSO.debut;
  f.annuel.disabled = !f.chaque_annee.checked;
  if (!c) $("#ap-reglages").open = true;
}
function dessinerArchives(el, periodes) {
  const table = (p) => `<div class="tableau-defile"><table><thead><tr><th>Appareil</th><th>kWh</th>${entetesTarifs(p.offre)}</tr></thead><tbody>`
    + p.appareils.map((x) => bilanSimple(x, p.offre)).map((a) => `<tr><td>${esc(a.nom)}</td><td>${approx(a)}${kwhAp(a.total_kwh)}</td>${cellulesTarifs(a, p.offre)}</tr>`).join("") + "</tbody></table></div>";
  el.innerHTML = "<h2>Périodes précédentes</h2>" + periodes.map((p) => `<details class="pli"><summary><span>Du ${dateHeureFr(p.debut)} au ${dateHeureFr(p.fin)}</span><small>${p.auto ? "remise à zéro automatique" : "remise à zéro à la main"}</small><svg class="ic" aria-hidden="true"><use href="#i-bas"/></svg></summary>${p.appareils.length ? table(p) : "<p>Aucune consommation sur cette période.</p>"}</details>`).join("")
    + (periodes[0].auto ? "" : `<div class="barre-outils admin"><button type="button" class="secondaire" id="ap-annuler">Annuler la dernière remise à zéro</button></div>`)
    + `<p class="note">Ces bilans sont dans la base de l'add-on, donc dans vos sauvegardes SQL et celles de Home Assistant.</p>`;
}
async function reglerLibre(action) {
  try {
    const r = await api("api/appareils/compteur", postJson({ quel: "libre", action }));
    AP.demande++;
    AP.libre = r.compteur; AP.dates = false;
    await (r.compteur ? afficherAppareils(r) : appareils());
  } catch (e) { alert(e.message); }
}
async function reglerCompteur(corps, message) {
  const msg = $("#ap-compteur-msg");
  msg.textContent = "Calcul…";
  try {
    const r = await api("api/appareils/compteur", postJson(corps));
    AP.demande++;
    msg.textContent = message;
    await afficherAppareils(r);
  } catch (e) { msg.textContent = `⚠️ ${e.message}`; $("#ap-reglages").open = true; }
}
async function appareils() {
  if (!$("#ap-fin").value) {
    $("#ap-fin").value = iso(new Date());
    $("#ap-debut").value = iso(new Date(Date.now() - 30 * 864e5));
  }
  let r;
  const n = ++AP.demande;
  $("#ap-csv").disabled = true;
  try {
    if (!AP.mode || AP.mode === "compteur") r = await api("api/appareils/compteur");
    if (n !== AP.demande) return;  // un autre affichage a été demandé entre-temps
    if (!AP.mode) AP.mode = r.compteur ? "compteur" : "annee";  // première visite : le contrat s'il est réglé
    if (AP.mode === "annee") r = await api("api/appareils/compteur?quel=annee");
    if (AP.mode === "periode") {
      if (!AP.dates) { r = await api("api/appareils/compteur?quel=libre"); if (n !== AP.demande) return; AP.libre = r.compteur; }
      if (AP.dates || !AP.libre) { dessinerCompteur(null); r = await api(`api/appareils?debut=${$("#ap-debut").value}&fin=${$("#ap-fin").value}`); }
    }
    if (n !== AP.demande) return;
  } catch (e) {
    if (n !== AP.demande) return;
    AP.donnees = null; $("#ap-vue").hidden = false; $("#ap-detail").hidden = $("#ap-complet").hidden = $("#ap-archives").hidden = true;
    $("#ap-liste").innerHTML = `<p class="note">⚠️ ${esc(e.message)}</p>`;
    return;
  }
  await afficherAppareils(r);
}
async function afficherAppareils(r) {
  dessinerCompteur(r.compteur || null);
  if (!r.appareils) {  // compteur pas encore réglé
    AP.donnees = null; $("#ap-vue").hidden = $("#ap-complet").hidden = true;
    return;
  }
  AP.donnees = r;
  $("#ap-vue").hidden = false; $("#ap-complet").hidden = !r.appareils.length;
  if (!r.appareils.length) {
    $("#ap-detail").hidden = true;
    $("#ap-liste").innerHTML = `<p>Aucun appareil suivi pour l'instant.</p><p class="note">Ajoutez vos prises et compteurs dans Home Assistant : <b>Paramètres → Tableaux de bord → Énergie → Appareils individuels</b>. Ils apparaîtront ici avec leur historique.</p>`;
    return;
  }
  $("#ap-csv").disabled = false;
  dessinerListe($("#ap-liste"), r);
  dessinerTableau($("#ap-table"), r);
  await choisirAppareil(r.appareils.some((a) => a.id === AP.id) ? AP.id : r.appareils[0].id);
}
/* Liste : du plus gourmand au plus sobre, barre à la mesure des kWh et aux couleurs du tarif */
function dessinerListe(el, r) {
  const actifs = r.appareils.filter(aConsomme), muets = r.appareils.filter((a) => !actifs.includes(a)), max = Math.max(1e-9, ...actifs.map((a) => a.total_kwh));
  const perdus = muets.filter((a) => a.joignable === false).length, s = muets.length > 1 ? "s" : "";
  const jauge = (a) => COUL.flatMap((c) => ["HC", "HP"].map((t) => [c, t, a.detail[c]?.[t] || 0])).filter((x) => x[2] > 0)
    .map(([c, t, v]) => `<i style="width:${((100 * v) / max).toFixed(2)}%;background:${VAR(c, t)}"></i>`).join("");
  const ligne = (a) => `<button type="button" class="ap-item" data-ap="${esc(a.id)}" aria-pressed="false"><span class="ap-nom">${esc(a.nom)}${a.ecarte_kwh ? ` <span title="${esc(noteEcarte(a.ecarte_kwh))}">⚠️</span>` : ""}</span><b>${eurAp(a.cout)}</b>`
    + `<span class="ap-jauge">${jauge(a)}</span><small>${approx(a)}${kwhAp(a.total_kwh)} kWh${deuxTarifs(r.offre) && a.total_kwh ? ` · ${nf((100 * a.hc_kwh) / a.total_kwh, 0)} % en heures creuses` : ""}</small></button>`;
  el.innerHTML = `<h2>${actifs.length} appareil${actifs.length > 1 ? "s" : ""}</h2>`
    + (actifs.length ? `<div class="ap-classement">${actifs.map(ligne).join("")}</div>${actifs.length > 8 ? `<button type="button" class="secondaire" id="ap-voir-tout">Voir les ${actifs.length} appareils</button>` : ""}`
      : `<p>${r.compteur ? "Rien de compté pour l'instant : les chiffres arrivent à chaque heure terminée." : "Aucune consommation sur cette période."}</p>`)
    + (muets.length ? `<details class="pli"><summary><span>Rien consommé</span><small>${muets.length} appareil${s}${perdus ? `, dont ${perdus} ne répond${perdus > 1 ? "ent" : ""} pas` : ""}</small><svg class="ic" aria-hidden="true"><use href="#i-bas"/></svg></summary>`
      + `<div class="ap-etats">${muets.map((a) => `<div><span>${esc(a.nom)}</span><span>${etatAppareil(a)}</span></div>`).join("")}</div>`
      + `<p class="note">Un appareil passe dans la liste dans l'heure qui suit sa première consommation.</p></details>` : "");
}
function dessinerTableau(el, r) {
  const noms = Object.fromEntries(r.appareils.map((a) => [a.id, a.nom])), hc = deuxTarifs(r.offre);
  const ligne = (a) => `<tr><td><button type="button" class="ap-lien" data-ap="${esc(a.id)}" aria-pressed="false">${esc(a.nom)}</button>`
    + `${a.compris_dans ? `<br><small class="note">compris dans ${esc(noms[a.compris_dans] || a.compris_dans)}</small>` : ""}</td>`
    + `<td>${approx(a)}${kwhAp(a.total_kwh)}${a.ecarte_kwh ? ` <span title="${esc(noteEcarte(a.ecarte_kwh))}">⚠️</span>` : ""}</td>`
    + `${hc ? `<td class="ap-part">${a.total_kwh ? `${nf((100 * a.hc_kwh) / a.total_kwh, 0)} %` : "—"}</td>` : ""}${cellulesTarifs(a, r.offre)}</tr>`;
  const table = (l) => `<div class="tableau-defile"><table><thead><tr><th>Appareil</th><th>kWh</th>${hc ? "<th class=\"ap-part\">Part en HC</th>" : ""}${entetesTarifs(r.offre)}</tr></thead><tbody>${l.map(ligne).join("")}</tbody></table></div>`;
  const actifs = r.appareils.filter(aConsomme);
  el.innerHTML = (actifs.length ? table(actifs) : "<p>Aucune consommation sur cette période.</p>")
    + (actifs.some((a) => a.estime) ? `<p class="note">≈ Estimé d'après la puissance mesurée : le compteur de l'appareil est resté à 0 (consommation trop petite, ou module qui ne compte pas).</p>` : "")
    + (actifs.some((a) => a.ecarte_kwh) ? `<p class="note">⚠️ Des heures ont été écartées : l'appareil y affichait plus que la maison entière. Après une coupure, un compteur peut renvoyer tout son total d'un coup.</p>` : "")
    + (actifs.length && actifs.every((a) => a.cout === null) ? `<p class="note">⚠️ Coût inconnu sur cette période : vérifiez vos prix dans <b>Budget › Mon offre</b>.</p>` : "")
    + `<p class="note">Coûts de l'énergie avec les prix de votre contrat (<b>Budget › Mon offre</b>), sans l'abonnement.${r.offre === "TEMPO" ? " Pastilles : couleur du jour Tempo, qui change à 6 h." : ""}${hc ? ` Heures creuses : ${esc(r.offre === "TEMPO" ? "22:00-06:00" : r.plages_hc)}.` : ""} `
    + "N'additionnez pas les lignes : un disjoncteur compte aussi les prises branchées derrière lui.</p>";
}
async function choisirAppareil(id) {
  AP.id = id;
  const r = AP.donnees, a = r.appareils.find((x) => x.id === id);
  document.querySelectorAll("#appareils [data-ap]").forEach((b) => {
    const choisi = b.dataset.ap === id;
    b.setAttribute("aria-pressed", String(choisi)); b.closest("tr")?.classList.toggle("ap-choisi", choisi);
  });
  $("#ap-detail").hidden = false;
  // Tous les appareils du tableau affiché, ceux qui n'ont rien consommé à la fin
  const options = (l) => [...l].sort((a, b) => a.nom.localeCompare(b.nom, "fr", { numeric: true })).map((x) => `<option value="${esc(x.id)}">${esc(x.nom)}</option>`).join("");
  const muets = r.appareils.filter((x) => !aConsomme(x));
  $("#ap-choix").innerHTML = options(r.appareils.filter(aConsomme)) + (muets.length ? `<optgroup label="Rien consommé sur la période">${options(muets)}</optgroup>` : "");
  $("#ap-choix").value = id;
  $("#ap-periode").textContent = r.debut === r.fin ? `le ${jourFr(r.fin, { day: "numeric", month: "long", year: "numeric" })}` : `du ${jourFr(r.debut, { day: "numeric", month: "long" })} au ${jourFr(r.fin, { day: "numeric", month: "long", year: "numeric" })}`;
  const tuile = (l, v, s, c = "") => `<div class="tuile ${c}"><div class="l">${l}</div><div class="v">${v}</div><div class="s">${s}</div></div>`;
  const hc = deuxTarifs(r.offre), part = (k) => (a.total_kwh ? `${nf((100 * a[k]) / a.total_kwh, 0)} % des kWh` : "");
  $("#ap-tuiles").innerHTML = tuile(a.estime ? "Consommation estimée" : "Consommation", `${approx(a)}${kwhAp(a.total_kwh)}<small>kWh</small>`, "")
    + tuile("Coût", eurAp(a.cout), OFFRES_AP[r.offre])
    + (hc ? tuile("Heures creuses", eurAp(a.hc_cout), `${kwhAp(a.hc_kwh)} kWh · ${part("hc_kwh")}`) + tuile("Heures pleines", eurAp(a.hp_cout), `${kwhAp(a.hp_kwh)} kWh · ${part("hp_kwh")}`) : "");
  const cs = r.offre === "TEMPO" ? COULEURS_AP.filter((c) => a.couleurs?.[c] && a.couleurs[c].hc_kwh + a.couleurs[c].hp_kwh > 0) : [];
  const somme = (x, y) => (x === null || y === null ? null : x + y);
  $("#ap-couleurs").innerHTML = cs.length ? `<table><thead><tr><th>Jour Tempo</th><th>kWh</th>${entetesTarifs(r.offre)}</tr></thead><tbody>` + cs.map((c) => {
    const d = a.couleurs[c];
    return `<tr><td><i class="puce ${c}"></i>${LIB[c]}</td><td>${kwhAp(d.hc_kwh + d.hp_kwh)}</td>${cellulesTarifs({ ...d, cout: somme(d.hc_cout, d.hp_cout) }, r.offre)}</tr>`;
  }).join("") + "</tbody></table>" : "";
  dessinerGraphe(a, r);
  const T = !horsTempo();
  $("#ap-jours").innerHTML = `<thead><tr><th>Jour</th>${T ? "<th><span class=\"ap-part\">Couleur</span></th>" : ""}<th>kWh</th>${entetesTarifs(r.offre)}</tr></thead><tbody>`
    + a.jours.slice().reverse().map((j) => `<tr><td>${jourFr(j.jour)}${j.complet ? "" : " *"}</td>${T ? `<td>${j.couleur ? `<i class="puce ${j.couleur}" title="${LIB[j.couleur]}"></i><span class="ap-part">${LIB[j.couleur]}</span>` : "—"}</td>` : ""}<td>${kwhAp(j.total_kwh)}${j.ecarte_kwh ? ` <span title="${noteEcarte(j.ecarte_kwh)}">⚠️</span>` : ""}</td>`
      + `${cellulesTarifs(j, r.offre)}</tr>`).join("") + "</tbody>";
  const jour = $("#ap-jour").value;
  if (!jour || jour < r.debut || jour > r.fin) {  // dernier jour où l'appareil a vraiment consommé
    const max = Math.max(...a.jours.map((j) => j.total_kwh));
    $("#ap-jour").value = (a.jours.findLast?.((j) => j.complet && j.total_kwh > max * 0.2) || a.jours[a.jours.length - 1]).jour;
  }
  await journeeAppareil();
}
/* Graphique : par mois quand la période est longue, puis les jours d'un mois, puis les heures d'un jour */
const moisAp = (m, court) => new Date(`${m}-15T12:00:00`).toLocaleDateString("fr-FR", court ? { month: "short" } : { month: "long", year: "numeric" });
function parMois(jours) {
  const plus = (x, y) => (x === null || y === null || y === undefined ? null : x + y), M = new Map();
  for (const j of jours) {
    const cle = j.jour.slice(0, 7);
    if (!M.has(cle)) M.set(cle, { jour: `${cle}-01`, mois: cle, couleur: null, complet: true, total_kwh: 0, hc_kwh: 0, hp_kwh: 0, cout: 0, hc_cout: 0, hp_cout: 0, ecarte_kwh: 0, detail: {}, detail_cout: {} });
    const m = M.get(cle);
    for (const k of ["total_kwh", "hc_kwh", "hp_kwh", "cout", "hc_cout", "hp_cout", "ecarte_kwh"]) m[k] = plus(m[k], j[k]);
    for (const d of ["detail", "detail_cout"]) for (const [c, l] of Object.entries(j[d])) for (const [t, v] of Object.entries(l)) (m[d][c] ||= {})[t] = plus(m[d][c][t] ?? 0, v);
    m.complet &&= j.complet;
  }
  return [...M.values()];
}
function dessinerGraphe(a, r) {
  const debut = a.jours.findIndex((j) => j.total_kwh > 0), suivis = debut > 0 ? a.jours.slice(debut) : a.jours;  // rien avant sa première consommation
  const mois = parMois(suivis);
  if (!mois.some((m) => m.mois === AP.mois) || mois.length < 2) AP.mois = null;
  const pas = AP.mois || mois.length < 2 ? "jour" : AP.pas || (suivis.length > 62 ? "mois" : "jour");
  const l = pas === "mois" ? mois : AP.mois ? suivis.filter((j) => j.jour.startsWith(AP.mois)) : suivis, euros = AP.unite === "eur" && a.cout !== null;
  $("#ap-tout").hidden = !AP.mois;
  $("#ap-reglage-graphe [data-reglage=pas]").hidden = mois.length < 2 || !!AP.mois;
  $("#ap-graphe-titre").textContent = AP.mois ? moisAp(AP.mois) : "";
  for (const [n, v] of [["unite", euros ? "eur" : "kwh"], ["pas", pas]]) $(`#ap-reglage-graphe [data-reglage=${n}]`).querySelectorAll("button").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.val === v)));
  $("#ap-reglage-graphe [data-val=eur]").disabled = a.cout === null;
  const texte = (i) => {
    const j = l[i];
    return `<b>${j.mois ? moisAp(j.mois) : jourFr(j.jour, { weekday: "long", day: "numeric", month: "long" })}</b>${j.couleur && !horsTempo() ? ` · <span class="t-${j.couleur.toLowerCase()}">${LIB[j.couleur]}</span>` : ""}`
      + `<br>${kwhAp(j.total_kwh)} kWh<br>${bulleCout(j, r.offre)}${j.ecarte_kwh ? `<br><i>${noteEcarte(j.ecarte_kwh)}</i>` : ""}${j.complet ? "" : `<br><i>${j.mois ? "mois en cours" : "journée incomplète"}</i>`}`;
  };
  barresEmpilees($("#ap-graphe"), euros ? l.map((j) => ({ ...j, total_kwh: j.cout, detail: j.detail_cout })) : l,
    { fin: true, texte, etiquette: pas === "mois" ? (j) => moisAp(j.mois, true) : null, moyenne: euros ? eurAp : null });
  $("#ap-graphe").querySelectorAll("[data-bulle]").forEach((n) => { n.style.cursor = "pointer"; n.addEventListener("click", () => {
    const j = l[n.dataset.bulle];
    if (j.mois) { AP.mois = j.mois; dessinerGraphe(a, r); return; }
    $("#ap-jour").value = j.jour; journeeAppareil();
  }); });
  const vues = COULEURS_AP.filter((c) => l.some((j) => j.detail[c]));
  $("#ap-legende").innerHTML = (r.offre === "TEMPO" ? vues.map((c) => `<i class="puce ${c}"></i>${LIB[c]}`).join(" &nbsp; ") + " · " : "") + (deuxTarifs(r.offre) ? "rayé : heures creuses. " : "")
    + (pas === "mois" ? "Cliquez sur un mois pour voir ses jours." : "Cliquez sur un jour pour le voir heure par heure, plus bas.");
}
async function journeeAppareil() {
  const el = $("#ap-heures"), id = AP.id, jour = $("#ap-jour").value;
  if (!jour) return;
  let r;
  try { r = await api(`api/appareils/journee?id=${encodeURIComponent(id)}&jour=${jour}${AP.donnees.appareils.find((x) => x.id === id)?.estime ? "&estime=1" : ""}`); } catch (e) {
    el.innerHTML = ""; $("#ap-jour-resume").textContent = e.message;
    return;
  }
  if (id !== AP.id || jour !== $("#ap-jour").value) return;  // un autre appareil ou un autre jour a été choisi entre-temps
  const t = r.total;
  $("#ap-jour-resume").innerHTML = `<b>${esc(r.nom)}</b> · ${approx(r)}${kwhAp(t.total_kwh)} kWh · ${bulleCout(t, r.offre)}${t.ecarte_kwh ? ` · ⚠️ ${noteEcarte(t.ecarte_kwh)}` : ""}`;
  const W = el.clientWidth || 800, H = el.clientHeight || 260, g = 52, b = 24, pas = (W - g) / 24;
  const max = arrondiMax(Math.max(1e-3, ...r.heures.map((h) => h.total_kwh)));
  let s = axeY(W, H, g, b, max, (v) => nf(v, max < 0.4 ? 3 : 2));
  for (let h = 0; h <= 24; h += 3) s += `<text x="${g + h * pas}" y="${H - 6}" text-anchor="${h === 24 ? "end" : "middle"}">${h} h</text>`;
  const textes = {};
  r.heures.forEach((h, i) => {
    const d = new Date(h.debut), x = g + d.getHours() * pas + 1;
    let y = H - b;
    for (const c of COUL) for (const k of ["HC", "HP"]) {
      const v = h.detail[c]?.[k] || 0, ht = (v / max) * (H - b - 10);
      if (v <= 0) continue;
      y -= ht;
      s += `<rect x="${x}" y="${y}" width="${Math.max(1, pas - 2)}" height="${ht}" rx="2" fill="${VAR(c, k)}" data-bulle="${i}"/>`;
    }
    const tarifs = Object.entries(h.detail).flatMap(([c, l]) => Object.keys(l).map((k) => (ETAT?.option === "BASE" ? "" : `${k}${horsTempo() ? "" : ` ${LIB[c]}`}`))).filter(Boolean).join(", ");
    textes[i] = `<b>${d.getHours()} h – ${d.getHours() + 1} h</b>${tarifs ? ` · ${tarifs}` : ""}<br>${nf(h.total_kwh, 3)} kWh<br>${bulleCout(h, r.offre)}`;
  });
  el.innerHTML = `<svg viewBox="0 0 ${W} ${H}" preserveAspectRatio="none">${s}</svg>`;
  brancherBulles(el, textes);
}
function appareilsCsv(r) {
  const n = (v) => (v === null ? "" : String(v).replace(".", ",")), t = (s) => `"${String(s).replace(/"/g, '""')}"`;
  const l = [["Appareil", "Jour", "Couleur", "kWh", "HC (kWh)", "HP (kWh)", "HC (€)", "HP (€)", "Coût (€)", "kWh écartés", "Estimé d'après la puissance"].join(";")];
  for (const a of r.appareils) for (const j of a.jours) l.push([t(a.nom), j.jour, horsTempo() ? "" : j.couleur || "", n(j.total_kwh), n(j.hc_kwh), n(j.hp_kwh), n(j.hc_cout), n(j.hp_cout), n(j.cout), n(j.ecarte_kwh), a.estime ? "oui" : ""].join(";"));
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob(["\ufeff" + l.join("\r\n")], { type: "text/csv;charset=utf-8" }));
  a.download = `linky-tic-appareils-${r.debut}-${r.fin}.csv`;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}
$("#ap-charger").onclick = async (ev) => {
  const b = ev.currentTarget;
  b.disabled = true; b.textContent = "Lecture…"; AP.dates = true;
  try { await appareils(); } finally { b.disabled = false; b.textContent = "Afficher"; }
};
$("#ap-csv").onclick = () => appareilsCsv(AP.donnees);
/* Sauvegarde SQL : sur ce PC, ou vers les destinations de Réglages › Données et sauvegardes */
function fermerSauvegarde() { $("#ap-sauver").hidden = true; $("#ap-sql").setAttribute("aria-expanded", "false"); }
$("#ap-sql").onclick = async () => {
  const el = $("#ap-sauver");
  if (!el.hidden) { fermerSauvegarde(); return; }
  el.hidden = false; $("#ap-sql").setAttribute("aria-expanded", "true");
  el.innerHTML = "<p class=\"note\">Lecture des destinations…</p>";
  let D = [], erreur = "";
  try { D = (await api("api/sauvegardes")).destinations; } catch (e) { erreur = e.message; }
  const actives = D.filter((d) => d.actif).length;
  el.innerHTML = `<div class="barre-outils"><a href="api/base/export?appareils=1" download><button type="button">Télécharger sur cet appareil</button></a>`
    + D.map((d) => `<button type="button" class="secondaire" data-vers="${esc(d.id)}">Envoyer vers ${esc(d.nom)}</button>`).join("")
    + (actives > 1 ? `<button type="button" class="secondaire" data-vers="">Envoyer partout</button>` : "") + `</div><p id="ap-sauver-etat" role="status" hidden></p>`
    + `<p class="note">${erreur ? `⚠️ ${esc(erreur)}<br>` : D.length ? "" : `Pour l'envoyer aussi vers un NAS, un cloud ou un disque, ajoutez une destination dans <a href="#/donnees">Réglages › Données et sauvegardes</a>.<br>`}`
    + "Le fichier <code>linky_tic_appareils_…</code> contient toute la base : vos relevés, vos prix et ces compteurs. Chaque destination garde ces copies à part, sans toucher à vos sauvegardes automatiques.</p>";
};
$("#ap-sauver").onclick = async (ev) => {
  const b = ev.target.closest("[data-vers]");
  if (!b) return;
  const etat = $("#ap-sauver-etat"), boutons = $("#ap-sauver").querySelectorAll("[data-vers]");
  etat.hidden = false; etat.textContent = "Export et envoi…"; boutons.forEach((x) => (x.disabled = true));
  try {
    const { resultats } = await api(`api/sauvegardes/${b.dataset.vers ? `${b.dataset.vers}/` : ""}envoyer?appareils=1`, { method: "POST" });
    etat.innerHTML = resultatsEnvoi(resultats);
  } catch (e) { etat.textContent = `⚠️ ${e.message}`; }
  boutons.forEach((x) => (x.disabled = false));
};
document.querySelectorAll("#ap-mode button").forEach((b) => (b.onclick = () => {
  AP.mode = b.dataset.mode; localStorage.setItem("lt-ap-mode", AP.mode); AP.dates = false; AP.mois = null;
  document.querySelectorAll("#ap-mode button").forEach((x) => x.classList.toggle("actif", x === b));
  appareils();
}));
$("#f-ap-compteur").elements.chaque_annee.onchange = (ev) => { $("#f-ap-compteur").elements.annuel.disabled = !ev.target.checked; };
$("#f-ap-compteur").onsubmit = (ev) => {
  ev.preventDefault();
  const f = ev.target.elements;
  reglerCompteur({ action: "regler", depuis: f.depuis.value, annuel: f.chaque_annee.checked ? f.annuel.value : "" }, "Enregistré.");
};
$("#ap-zero").onclick = async (ev) => {
  const b = ev.currentTarget;
  if (AP.mode === "periode") {
    if (!confirm("Remettre à zéro la période libre ?\n\nElle comptera à partir de maintenant. Rien n'est effacé : vous pourrez toujours choisir des dates, et « Mon contrat » et « Année civile » ne changent pas.")) return;
    b.disabled = true;
    try { await reglerLibre("zero"); } finally { b.disabled = false; }
    return;
  }
  if (!confirm("Remettre à zéro le compteur de tous les appareils ?\n\nLe bilan de la période est gardé dans « Périodes précédentes », et rien n'est effacé dans Home Assistant. Pour garder aussi une copie sur votre PC, annulez et cliquez d'abord sur « Sauvegarde SQL ».")) return;
  b.disabled = true;
  try { await reglerCompteur({ action: "zero" }, "Remis à zéro."); } finally { b.disabled = false; }
};
for (const el of ["#ap-archives", "#ap-libre"]) $(el).onclick = (ev) => {
  if (ev.target.closest("#ap-reprendre")) { AP.dates = false; appareils(); return; }
  if (!ev.target.closest("#ap-annuler") || !confirm("Annuler la dernière remise à zéro ? Le compteur reprendra là où il en était.")) return;
  if (AP.mode === "periode") reglerLibre("annuler"); else reglerCompteur({ action: "annuler" }, "Remise à zéro annulée.");
};
const surUneColonne = () => $("#ap-detail").offsetTop > $("#ap-liste").offsetTop + 40;  // écran étroit : le détail est sous la liste
for (const el of ["#ap-liste", "#ap-table"]) $(el).onclick = (ev) => {
  if (ev.target.closest("#ap-voir-tout")) { $("#ap-liste").classList.add("tout"); return; }
  const b = ev.target.closest("[data-ap]");
  if (!b) return;
  choisirAppareil(b.dataset.ap);
  if (el === "#ap-table" || surUneColonne()) $("#ap-detail").scrollIntoView({ behavior: "smooth" });
};
$("#ap-retour").onclick = () => $("#ap-liste").scrollIntoView({ behavior: "smooth" });
$("#ap-reglage-graphe").onclick = (ev) => {
  const b = ev.target.closest("button"), a = AP.donnees?.appareils.find((x) => x.id === AP.id);
  if (!b || !a) return;
  if (b.id === "ap-tout") { AP.mois = null; AP.pas = "mois"; }
  else if (b.parentElement.dataset.reglage === "unite") localStorage.setItem("lt-ap-unite", (AP.unite = b.dataset.val));
  else AP.pas = b.dataset.val;
  dessinerGraphe(a, AP.donnees);
};
$("#ap-choix").onchange = (ev) => choisirAppareil(ev.target.value);
$("#ap-jour").onchange = () => journeeAppareil();
for (const [id, n] of [["#ap-prec", -1], ["#ap-suiv", 1]]) $(id).onclick = () => { if (!$("#ap-jour").value) return; const d = new Date($("#ap-jour").value + "T12:00:00"); d.setDate(d.getDate() + n); $("#ap-jour").value = iso(d); journeeAppareil(); };

/* ------------------------------------------------------------ navigation */
/* ------------------------------------------------------------ configuration hors Home Assistant OS (LXC…) */
async function config() {
  const c = await api("api/configuration"), f = $("#f-config");
  $("#cf-bienvenue").hidden = c.configure;
  $("#cf-etat").textContent = c.configure ? `Source : ${c.source === "mqtt" ? "Zigbee2MQTT" : "Home Assistant"}` : "Pas encore configuré";
  for (const r of f.querySelectorAll("input[name=source]")) r.checked = r.value === (c.source || "mqtt");
  for (const k of ["zlinky_mqtt_hote", "zlinky_mqtt_port", "zlinky_mqtt_topic", "zlinky_mqtt_utilisateur", "ha_url", "prm"]) f[k].value = c[k] ?? "";
  f.zlinky_mqtt_tls.checked = !!c.zlinky_mqtt_tls;
  f.option_tarifaire.value = c.option_tarifaire || "auto";
  f.zlinky_mqtt_mot_de_passe.value = ""; f.ha_jeton.value = "";
  f.zlinky_mqtt_mot_de_passe.placeholder = c.zlinky_mqtt_mot_de_passe ? "enregistré (inchangé si vide)" : "";
  f.ha_jeton.placeholder = c.ha_jeton ? "enregistré (inchangé si vide)" : "";
}
function lireConfig() {
  const f = $("#f-config"), o = { source: f.querySelector("input[name=source]:checked")?.value, zlinky_mqtt_tls: f.zlinky_mqtt_tls.checked, option_tarifaire: f.option_tarifaire.value };
  for (const k of ["zlinky_mqtt_hote", "zlinky_mqtt_port", "zlinky_mqtt_topic", "zlinky_mqtt_utilisateur", "zlinky_mqtt_mot_de_passe", "ha_url", "ha_jeton", "prm"]) o[k] = f[k].value.trim();
  return o;
}
const posterConfig = (chemin, o) => api(chemin, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(o) });
$("#cf-tester-mqtt").onclick = async () => {
  $("#cf-res-mqtt").textContent = "Connexion et attente d'un message du ZLinky (10 s au plus)…";
  const r = await posterConfig("api/configuration/tester-mqtt", lireConfig());
  $("#cf-res-mqtt").innerHTML = `${r.ok ? "✅" : "⚠️"} ${esc(r.message)}`;
};
$("#cf-tester-ha").onclick = async () => {
  $("#cf-res-ha").textContent = "Connexion…";
  const r = await posterConfig("api/configuration/tester-ha", lireConfig());
  $("#cf-res-ha").innerHTML = `${r.ok ? "✅" : "⚠️"} ${esc(r.message)}`;
};
$("#cf-enregistrer").onclick = async () => {
  const r = await posterConfig("api/configuration", lireConfig());
  $("#cf-statut").innerHTML = `${r.ok ? "✅" : "⚠️"} ${esc(r.message)}`;
  if (r.ok) setTimeout(() => location.reload(), 8000);
};

async function aide() {  // la version est déjà remplie dans le formulaire de signalement
  const version = ETAT?.version;
  if (version) $("#ai-bug").href = `https://github.com/Marlboro62/linky-tic-addon/issues/new?template=bug.yml&version=${encodeURIComponent(version)}`;
}

const VUES = { production, logement, appareils, accueil, conso, mois, offres, comparatif: comparatifVue, reseau: reseauVue, exports: exportsVue, jours, courbe, puissance, prix, etat, config, aide };
// Pages : une page montre une section, entière ou seulement les cartes de « voir ». Le même plan sert aux deux menus.
const MENUS = [
  { id: "accueil", nom: "Accueil", ic: "accueil", pages: [{ id: "accueil", nom: "Accueil", section: "accueil" }] },
  { id: "consommation", nom: "Consommation", court: "Conso", ic: "eclair", pages: [
    { id: "annees", nom: "Années", ic: "comparatif", section: "conso", grille: true, aide: "Combien vous consommez par année et par période de contrat.", voir: ["#a-unite", "#a-annees", "#a-periodes", "#a-repartition"] },
    { id: "par-mois", nom: "Mois", ic: "mois", section: "conso", grille: true, aide: "Vos mois comparés d'une année à l'autre.", voir: ["#a-unite", "#a-mois-barres", "#a-mois-courbe", "#a-glissant"] },
    { id: "jours", nom: "Jours", section: "jours", aide: "Chaque jour avec sa couleur, ses heures creuses et son coût." },
    { id: "courbe", nom: "Courbe 30 min", section: "courbe", aide: "Le détail d'une journée, demi-heure par demi-heure." },
    { id: "appareils", nom: "Appareils", section: "appareils", cachee: true, aide: "Ce que chaque appareil suivi par Home Assistant consomme et coûte avec votre contrat." }] },
  { id: "solaire", nom: "Production", court: "Solaire", ic: "soleil", pages: [  // affiché seulement si une production est relevée
    { id: "production", nom: "Résumé", ic: "soleil", section: "production", cachee: true, aide: "Ce que vos panneaux produisent, ce que vous consommez sur place et ce qui part sur le réseau.", voir: ["#pr-tuiles", "#pr-graphe", "#pr-repartition"] },
    { id: "production-annees", nom: "Années", ic: "comparatif", section: "production", cachee: true, aide: "Votre production année par année, et votre contrat de rachat si vous vendez.", voir: ["#pr-ans", "#pr-annees", "#pr-contrat"] },
    { id: "production-mois", nom: "Mois", ic: "mois", section: "production", cachee: true, aide: "Vos mois comparés d'une année à l'autre, et votre autoconsommation.", voir: ["#pr-compare", "#pr-auto-table", "#pr-mois"] },
    { id: "production-jours", nom: "Jours", ic: "jours", section: "production", cachee: true, aide: "Les 30 derniers jours, un par un.", voir: ["#pr-graphe", "#pr-jours"] }] },
  { id: "budget", nom: "Budget", ic: "prix", pages: [
    { id: "bilan", nom: "Bilan mensuel", ic: "mois", section: "mois", aide: "Ce que vous payez, comparé à ce que vous consommez." },
    { id: "offre", nom: "Mon offre", ic: "prix", section: "prix", aide: "Votre contrat et les prix appliqués." },
    { id: "comparer", nom: "Comparer", ic: "comparatif", section: "comparatif", aide: "Votre consommation réelle chiffrée avec les autres offres." },
    { id: "catalogue", nom: "Catalogue", ic: "offres", section: "offres", aide: "Les offres connues, par fournisseur." }] },
  { id: "reseau", nom: "Tempo et réseau", ic: "reseau", pages: [
    { id: "tempo", nom: "Tempo", ic: "jours", section: "reseau", aide: "Les couleurs à venir et les jours restants.", voir: ["#rs-maj", "#rs-resume", "#rs-a-venir", "#rs-tempo", "#rs-ejp"] },
    { id: "ecowatt", nom: "EcoWatt et pointes", ic: "reseau", section: "reseau", aide: "Les tensions prévues sur le réseau électrique.", voir: ["#rs-maj", "#rs-ecowatt", "#rs-pp"] },
    { id: "carbone", nom: "Carbone", ic: "carbone", section: "reseau", aide: "Le CO₂ de l'électricité en ce moment.", voir: ["#rs-maj", "#rs-carbone"] },
    { id: "enedis", nom: "Enedis", ic: "etat", section: "reseau", aide: "L'état des services d'Enedis.", voir: ["#rs-maj", "#rs-enedis"] }] },
  { id: "logement", nom: "Logement", ic: "logement", pages: [
    { id: "etiquette", nom: "Étiquette énergie", ic: "logement", section: "logement", aide: "Une note estimée de A à G. Ce n'est pas un DPE." },
    { id: "puissance", nom: "Puissance", section: "puissance", aussi: "conso", aide: "Votre abonnement est-il à la bonne taille ?" }] },
  { id: "reglages", nom: "Réglages", ic: "config", admin: true, pages: [
    { id: "compteur", nom: "Compteur", ic: "etat", section: "etat", aide: "Ce que le Linky envoie, et le journal de l'add-on.", voir: ["#e-compteur", "#e-capteur", "#e-journal"] },
    { id: "alertes", nom: "Alertes", ic: "cloche", section: "etat", aide: "Quand et comment être prévenu.", voir: ["#nt-alertes"] },
    { id: "exports", nom: "Exports", section: "exports", aide: "Envoyer vos données vers d'autres outils." },
    { id: "donnees", nom: "Données et sauvegardes", ic: "base", section: "etat", aide: "Importer, corriger et protéger votre historique.", voir: ["#e-base", "#edf-rapport", "#enedis-rapport", "#med-rapport", "#releves-liste", "#sauv-liste"] },
    { id: "acces", nom: "Accès", ic: "cle", section: "etat", aide: "Le mot de passe de l'interface.", voir: ["#ac-statut"] },
    { id: "configuration", nom: "Configuration", section: "config", cachee: true, aide: "Où lire le ZLinky et Home Assistant." },
    { id: "aide", nom: "Aide et contact", section: "aide", aide: "Signaler un problème, proposer une idée ou poser une question." }] },
];
const PAGES = MENUS.flatMap((m) => m.pages.map((p) => Object.assign(p, { menu: m, ic: p.ic || (p.id === "configuration" ? "config" : p.id) })));
let PAGE = PAGES[0], ALERTES = {};
const DERNIERE = {};  // dernière page vue de chaque menu : on y revient en rouvrant le menu
const pagesDe = (m) => m.pages.filter((p) => !p.cachee);
const boutonPage = (p, avecIcone) => `<button type="button" data-page="${p.id}"${p === PAGE ? ' class="actif" aria-current="page"' : ""}>${avecIcone ? icone(p.ic) : ""}<span>${p.nom}</span></button>`;
function dessinerMenus() {
  const M = PAGE.menu, P = pagesDe(M), cote = $("#nav-cote"), mobile = $("#nav-mobile"), menus = MENUS.filter((m) => pagesDe(m).length);
  $("#nav-haut").innerHTML = menus.map((m) => `<button type="button" data-menu="${m.id}" class="${m === M ? "actif" : ""}${m.admin ? " admin" : ""}"${m === M ? ' aria-current="true"' : ""}>${icone(m.ic)}`
    + (m.court ? `<span class="long">${m.nom}</span><span class="court">${m.court}</span>` : `<span>${m.nom}</span>`) + "</button>").join("");
  $("#nav-pages").innerHTML = P.map((p) => boutonPage(p)).join("");
  $("#nav-pages").hidden = P.length < 2;
  cote.innerHTML = menus.map((m) => `<div class="${m.admin ? "admin" : ""}">${m.pages.length > 1 ? `<div class="groupe">${m.nom}</div>` : ""}${pagesDe(m).map((p) => boutonPage(p, true)).join("")}</div>`).join("");
  cote.classList.remove("ouvert"); mobile.setAttribute("aria-expanded", "false");
  mobile.innerHTML = `${icone("jours")}<span>${P.length > 1 ? `${M.nom} › ` : ""}<b>${PAGE.nom}</b></span>${icone("bas")}`;
  const actif = $("#nav-pages .actif");
  if (actif) $("#nav-pages").scrollLeft = actif.offsetLeft - 60;  // téléphone : l'onglet ouvert reste visible
  pointsAlerte();
}
function pointsAlerte() {
  const poser = (b, alertes) => {  // alertes : [[textes, niveau]…] ; un menu réunit celles de ses pages
    const l = alertes.flatMap(([t]) => t), rouge = alertes.some(([t, n]) => t.length && n === "rouge");
    if (l.length) { b.dataset.alerte = rouge ? "rouge" : "jaune"; b.title = l.join(" · "); } else { delete b.dataset.alerte; b.title = ""; }
  };
  for (const b of document.querySelectorAll("#nav-cote [data-page], #nav-pages [data-page]")) poser(b, [ALERTES[b.dataset.page] || [[], ""]]);
  for (const m of MENUS.filter((x) => pagesDe(x).length)) poser($(`#nav-haut [data-menu="${m.id}"]`), m.pages.map((p) => ALERTES[p.id] || [[], ""]));
  // Téléphone, menu à gauche : le menu est replié, son bouton porte l'alerte la plus grave
  const actives = Object.values(ALERTES).filter(([l]) => l.length).map(([, n]) => n), m = $("#nav-mobile");
  if (actives.length) m.dataset.alerte = actives.includes("rouge") ? "rouge" : "jaune"; else delete m.dataset.alerte;
}
function montrerPage(id, oui) {
  const p = PAGES.find((x) => x.id === id);
  if (p.cachee === !oui) return;
  p.cachee = !oui;
  dessinerMenus();
}
function montrerProduction(oui) {  // le menu entier
  const P = PAGES.filter((p) => p.menu.id === "solaire");
  if (P.every((p) => p.cachee === !oui)) return;
  for (const p of P) p.cachee = !oui;
  dessinerMenus();
}
// Nom d'une page, ou d'une section : les anciens liens (#/etat, #/prix, #/mois…) ouvrent la page qui l'a remplacée
const pageDe = (nom) => PAGES.find((p) => p.id === nom) || PAGES.find((p) => p.section === nom);
function ouvrir(nom, { garder = false } = {}) {
  let p = pageDe(nom) || PAGES[0];
  if ((ETAT?.lecture_seule && p.menu.admin) || (p.id === "appareils" && p.cachee)) p = PAGES[0];  // lien direct vers une page masquée
  PAGE = DERNIERE[p.menu.id] = p;
  const s = document.getElementById(p.section), grille = s.querySelector(".grille-reseau");
  document.querySelectorAll(".onglet").forEach((x) => x.classList.toggle("actif", x === s));
  s.classList.toggle("en-grille", !!p.grille);
  for (const x of [...s.children, ...(grille ? grille.children : [])]) {
    if (x !== grille) x.classList.toggle("hors-page", !!p.voir && !p.voir.some((v) => x.matches(v) || x.querySelector(v)));
  }
  dessinerMenus();
  $("#titre-page").hidden = !p.aide;
  $("#titre-page").innerHTML = p.aide ? `<h1>${p.nom}</h1><p>${p.aide}</p>` : "";
  // « #/etat » et non « #etat » : aucune section ne porte cet identifiant, le navigateur ne fait donc pas défiler la page
  history.replaceState(null, "", `#/${p.id}`);
  if (!garder) window.scrollTo(0, 0);
  for (const v of [p.section, p.aussi]) if (v) VUES[v]().catch((e) => console.error(e));
}
for (const id of ["#nav-pages", "#nav-cote"]) $(id).onclick = (ev) => { const b = ev.target.closest("[data-page]"); if (b) ouvrir(b.dataset.page); };
$("#nav-haut").onclick = (ev) => {
  const b = ev.target.closest("[data-menu]"), m = b && MENUS.find((x) => x.id === b.dataset.menu);
  if (m) ouvrir((DERNIERE[m.id] && !DERNIERE[m.id].cachee ? DERNIERE[m.id] : pagesDe(m)[0]).id);
};
$("#nav-mobile").onclick = () => $("#nav-mobile").setAttribute("aria-expanded", String($("#nav-cote").classList.toggle("ouvert")));
$("#nav-cote").onkeydown = (ev) => { if (ev.key === "Escape" && $("#nav-cote").classList.contains("ouvert")) { $("#nav-mobile").click(); $("#nav-mobile").focus(); } };
window.addEventListener("hashchange", () => { const p = pageDe(location.hash.replace(/^#\/?/, "")); if (p && p !== PAGE) ouvrir(p.id); });
// Disposition du menu, propre à ce navigateur : en haut avec des onglets, ou à gauche avec toutes les pages
{
  const b = $("#disposition"), racine = document.documentElement.dataset;
  const libelle = () => {
    const gauche = racine.menu === "gauche";
    b.innerHTML = icone(gauche ? "menu-gauche" : "menu-haut");
    b.title = `Menu ${gauche ? "à gauche" : "en haut"} (cliquer : ${gauche ? "en haut" : "à gauche"})`;
    b.setAttribute("aria-label", b.title);
  };
  b.onclick = () => {
    racine.menu = racine.menu === "gauche" ? "haut" : "gauche";
    localStorage.setItem("linky_tic_menu", racine.menu);
    libelle();
    ouvrir(PAGE.id, { garder: true });  // les graphiques sont redessinés à la nouvelle largeur
  };
  libelle();
}
dessinerMenus();
$("#j-charger").onclick = () => jours();
$("#j-csv").onclick = exporterCsv;
$("#c-jour").onchange = () => courbe();
$("#c-prec").onclick = () => decalerJour(-1);
$("#c-suiv").onclick = () => decalerJour(1);
// Version en haut de page, et « Bêta » à côté du nom s'il y a lieu : la stable et la bêta peuvent être installées ensemble.
fetch("api/sante").then((r) => r.json()).then(({ version }) => {
  const beta = /[a-z]/i.test(version || "");
  $("#m-version").hidden = !version;
  $("#m-version b").textContent = `v${version}`;
  $("#m-beta").hidden = !beta;
  if (beta) document.title = "Linky TIC (bêta)";
}).catch(() => {});
const etatPret = chargerEtat().catch(() => {});
// Page Production : affichée dès qu'une production est relevée (index EAIT en direct ou historique importé)
api("api/production").then((p) => { if (p.disponible) montrerProduction(true); }).catch(() => {});  // l'option du compteur (Tempo, base, HC) règle les écrans
setInterval(() => chargerEtat().catch(() => {}), 30000);
etatPret.then(alertes).catch((e) => console.error(e));
setInterval(() => alertes().catch(() => {}), 300000);

/* ------------------------------------------------------------ thème */
const THEMES = { auto: ["auto", "automatique"], sombre: ["lune", "sombre"], clair: ["soleil", "clair"] };
{
  // Un seul bouton : automatique → sombre → clair
  const ordre = Object.keys(THEMES), choix = document.documentElement.dataset.choixTheme || "auto", t = $("#theme");
  const suivant = ordre[(ordre.indexOf(choix) + 1) % ordre.length];
  t.innerHTML = icone((THEMES[choix] || THEMES.auto)[0]);
  t.title = `Thème ${(THEMES[choix] || THEMES.auto)[1]} (cliquer : ${THEMES[suivant][1]})`;
  t.setAttribute("aria-label", t.title);
  t.onclick = () => {
    localStorage.setItem("linky_tic_theme", suivant);
    location.reload();  // les graphiques sont redessinés avec les couleurs du thème
  };
}

/* ------------------------------------------------------------ corrections de la base */
const postJson = (o) => ({ method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(o) });
$("#f-couleur").addEventListener("submit", async (ev) => {
  ev.preventDefault();
  const f = new FormData(ev.target);
  const c = f.get("couleur");
  if (!confirm(c ? `Fixer la couleur du ${f.get("jour")} à ${LIB[c]} ? Elle remplacera celle du compteur.` : `Revenir à la couleur relevée pour le ${f.get("jour")} ?`)) return;
  try {
    await api("api/corrections/couleur", postJson({ jour: f.get("jour"), couleur: c }));
    $("#couleur-msg").textContent = "Enregistrée, jour recalculé.";
  } catch (e) { $("#couleur-msg").textContent = e.message; }
});
async function totauxCorriges() {
  const l = await api("api/corrections/totaux");
  $("#totaux-liste").innerHTML = l.map((t) => `<span class="note">${dateFr(t.jour)} : <b>${nf(t.kwh, 2)} kWh</b>
    <button type="button" class="secondaire" data-total="${t.jour}">Retirer</button></span>`).join("");
}
async function corrigerTotal(jour, kwh) {
  try {
    await api("api/corrections/total", postJson({ jour, kwh }));
    $("#total-msg").textContent = kwh === null ? "Correction retirée." : "Total enregistré.";
    await totauxCorriges();
  } catch (e) { $("#total-msg").textContent = e.message; }
}
$("#f-total").addEventListener("submit", (ev) => {
  ev.preventDefault();
  const f = new FormData(ev.target);
  if (confirm(`Fixer le total du ${dateFr(f.get("jour"))} à ${f.get("kwh")} kWh ? Il remplacera la valeur mesurée ; vous pourrez le retirer.`)) corrigerTotal(f.get("jour"), f.get("kwh"));
});
$("#totaux-liste").addEventListener("click", (ev) => {
  const j = ev.target.dataset.total;
  if (j && confirm(`Revenir à la valeur mesurée pour le ${dateFr(j)} ?`)) corrigerTotal(j, null);
});
let PERIODE_RELEVES = null;
$("#f-releves").addEventListener("submit", async (ev) => {
  ev.preventDefault();
  const f = Object.fromEntries(new FormData(ev.target));
  try {
    const r = await api(`api/corrections/releves?${new URLSearchParams(f)}`);
    PERIODE_RELEVES = r.nombre ? f : null;
    $("#releves-supprimer").disabled = !r.nombre;
    $("#releves-msg").textContent = `${r.nombre} relevé(s)` + (r.nombre > r.releves.length ? ` (${r.releves.length} premiers affichés)` : "");
    $("#releves-liste").innerHTML = r.releves.length
      ? `<table><thead><tr><th>Instant</th><th>Valeur</th><th>Source</th></tr></thead><tbody>`
        + r.releves.map((l) => `<tr><td>${new Date(l.instant).toLocaleString("fr-FR")}</td><td>${esc(String(l.valeur))}</td><td>${esc(l.source)}</td></tr>`).join("")
        + "</tbody></table>" : "";
  } catch (e) { $("#releves-msg").textContent = e.message; }
});
$("#releves-supprimer").onclick = async () => {
  const f = PERIODE_RELEVES;
  if (!f || !confirm(`Supprimer définitivement les relevés ${f.grandeur.toUpperCase()} du ${f.debut.replace("T", " ")} au ${f.fin.replace("T", " ")} ? Téléchargez la base avant si besoin.`)) return;
  try {
    const r = await api("api/corrections/supprimer", postJson({ ...f, confirmer: true }));
    $("#releves-msg").textContent = `${r.supprimes} relevé(s) supprimé(s), jours recalculés.`;
    $("#releves-liste").innerHTML = "";
    $("#releves-supprimer").disabled = true;
    PERIODE_RELEVES = null;
  } catch (e) { $("#releves-msg").textContent = e.message; }
};
$("#f-recalcul").addEventListener("submit", async (ev) => {
  ev.preventDefault();
  try {
    await api("api/corrections/recalculer", postJson(Object.fromEntries(new FormData(ev.target))));
    $("#recalcul-msg").textContent = "Recalcul lancé (voir le journal).";
  } catch (e) { $("#recalcul-msg").textContent = e.message; }
});

/* ------------------------------------------------------------ sauvegarde de la base */
$("#base-restaurer").onclick = async () => {
  const f = $("#base-fichier").files[0];
  if (!f) { $("#restaurer-msg").textContent = "Choisissez un export .sql.gz."; return; }
  if (!confirm(`Remplacer TOUTE la base par « ${f.name} » ? La base actuelle sera copiée dans /data/sauvegardes avant.`)) return;
  const fd = new FormData();
  fd.append("fichier", f, f.name);
  $("#restaurer-msg").textContent = "Restauration…";
  try {
    await api("api/base/restaurer", { method: "POST", body: fd });
    $("#restaurer-msg").textContent = "Base restaurée.";
  } catch (e) { $("#restaurer-msg").textContent = e.message; }
};
/* Sauvegardes automatiques : une fiche par destination */
const SAUV = { donnees: null };
const TYPE_SAUV = { cifs: "CIFS / SMB", nfs: "NFS", webdav: "WebDAV", dossier: "Dossier" };
const NOM_SAUV = { cifs: "Synology", nfs: "OMV", webdav: "Nextcloud", dossier: "Disque USB" };
function dernierEnvoi(c) {
  const d = c.dernier;
  return (d ? `Dernier envoi : <b>${new Date(d.le).toLocaleString("fr-FR")}</b> · ${esc(d.fichier)} (${Math.round(d.taille / 1024)} Ko)` : "Aucun envoi pour l'instant.")
    + (c.erreur ? `<br><span class="depasse">Dernière erreur : ${esc(c.erreur)}</span>` : "");
}
function ficheSauvegarde(c, ouverte) {
  const S = SAUV.donnees, racine = S.autonome ? "/mnt" : "/share", dossier = c.type === "dossier";
  const el = document.createElement("details");
  el.className = "sauv-fiche";
  el.open = ouverte;
  el.dataset.id = c.id || "";
  const statut = !c.id ? ["aucun", "nouvelle"] : c.erreur ? ["depassement", "en échec"] : c.support === "local" ? ["attention", "⚠️ disque local"] : !c.actif ? ["aucun", "en pause"] : c.dernier ? ["economie", "à jour"] : ["normal", "en attente"];
  const montes = S.partages.map((p) => `${p.chemin} (${p.type})`).join(", ");
  const identite = () => `<label>Utilisateur <input name="utilisateur" value="${esc(c.utilisateur || "")}" autocomplete="off"></label>
      <label>Mot de passe <input name="mot_de_passe" type="password" autocomplete="new-password" placeholder="${c.mot_de_passe ? "enregistré (inchangé si vide)" : ""}"></label>`;
  const champs = {
    cifs: () => `<label>Adresse du dossier <input name="adresse" value="${esc(c.adresse || "")}" placeholder="\\\\192.168.1.22\\HomeAssistant\\linky_tic" autocomplete="off"><span class="aide note">Comme dans l'Explorateur Windows</span></label>${identite()}`,
    nfs: () => `<label>Adresse du dossier <input name="adresse" value="${esc(c.adresse || "")}" placeholder="192.168.1.22:/volume1/HomeAssistant/linky_tic" autocomplete="off"><span class="aide note">Serveur, deux-points, puis chemin complet</span></label>
      <label>UID <input name="uid" type="number" min="0" value="${c.uid || 0}"><span class="aide note">À changer seulement si l'accès est refusé</span></label>
      <label>GID <input name="gid" type="number" min="0" value="${c.gid || 0}"></label>`,
    webdav: () => `<label>Dossier WebDAV <input name="url" value="${esc(c.url || "")}" placeholder="https://nas.local:5006/sauvegardes/linky_tic/"></label>${identite()}`,
    dossier: () => `<label>Dossier <input name="chemin" value="${esc(c.chemin || "")}" placeholder="${racine}/NAS/linky_tic" list="sauv-partages" autocomplete="off"><span class="aide note">${montes ? "Partages montés : " + esc(montes) : "Aucun partage réseau monté pour l'instant"}</span></label>`,
  };
  el.innerHTML = `<summary><b>${esc(c.nom || "Nouvelle destination")}</b> <span class="note">${TYPE_SAUV[c.type]}${c.id ? " · " + esc(c.adresse || c.chemin || c.url) : ""}</span> <span class="badge ${statut[0]}">${statut[1]}</span></summary>
    <form class="formulaire">
      <label>Nom <input name="nom" maxlength="60" value="${esc(c.nom || "")}" placeholder="${NOM_SAUV[c.type]}"></label>
      ${champs[c.type]()}
      <label>Fréquence (heures) <input name="frequence_h" type="number" min="1" max="720" value="${c.frequence_h || 24}"></label>
      <label>Copies gardées <input name="garder" type="number" min="1" max="365" value="${c.garder || 7}"></label>
      <div class="ligne-cases">
        <label><input type="checkbox" name="actif"${c.actif ? " checked" : ""}> Sauvegarde automatique activée</label>
        ${dossier ? `<label><input type="checkbox" name="exiger_reseau"${c.exiger_reseau !== false ? " checked" : ""}> Exiger un partage réseau (recommandé) : rien n'est copié si le NAS n'est pas monté. À décocher seulement pour un disque USB ou local</label>`
    : c.type === "webdav" ? `<label><input type="checkbox" name="verifier_ssl"${c.verifier_ssl !== false ? " checked" : ""}> Vérifier le certificat (décocher pour un certificat auto-signé)</label>` : ""}
      </div>
    </form>
    <div class="barre-outils" style="margin-top:10px">
      <button data-a="enregistrer">Enregistrer</button><button data-a="tester" class="secondaire">Tester</button>
      <button data-a="envoyer" class="secondaire">Envoyer maintenant</button><button data-a="retirer" class="danger">Retirer</button>
    </div>
    ${c.support === "local" ? `<p class="avis sauv-local">⚠️ <b>Ce dossier est sur le disque de cette installation, pas sur un NAS</b> : en cas de panne de ce disque, la copie est perdue avec la base.
      ${S.autonome ? "Montez le partage sur l'hôte et donnez-le au conteneur." : `Aucun stockage réseau n'est monté sur <code>${esc(c.chemin.split("/").slice(0, 3).join("/"))}</code>. Ajoutez-le dans Home Assistant (Paramètres → Système → Stockage), sous un nom qui n'existe pas encore dans <code>/share</code>, puis indiquez ce nom ici.`}</p>` : ""}
    <div class="etat-export">${c.id ? dernierEnvoi(c) : "Pas encore enregistrée."}</div>`;
  const f = el.querySelector("form"), etat = el.querySelector(".etat-export");
  const enregistrer = async () => {
    const o = { id: c.id, type: c.type };
    for (const i of f.elements) if (i.name) o[i.name] = i.type === "checkbox" ? i.checked : i.value;
    c = await api("api/sauvegardes", postJson(o));
    el.dataset.id = c.id;
  };
  const actions = {
    enregistrer: async () => { await enregistrer(); await sauvegardesUI(c.id, "Enregistré."); },
    tester: async () => { await enregistrer(); await sauvegardesUI(c.id, (await api(`api/sauvegardes/${c.id}/tester`, { method: "POST" })).message); },
    envoyer: async () => {
      await enregistrer();
      const r = (await api(`api/sauvegardes/${c.id}/envoyer`, { method: "POST" })).resultats[0];
      await sauvegardesUI(c.id, r.ok ? "Sauvegarde envoyée." : "");
    },
    retirer: async () => {
      if (c.id) {
        if (!confirm(`Retirer la destination « ${c.nom} » ? Les copies déjà envoyées restent en place.`)) return;
        await api(`api/sauvegardes/${c.id}`, { method: "DELETE" });
      }
      el.remove();
    },
  };
  f.onsubmit = (ev) => { ev.preventDefault(); el.querySelector("[data-a=enregistrer]").click(); };
  el.querySelectorAll("[data-a]").forEach((b) => (b.onclick = async () => {
    const boutons = el.querySelectorAll("[data-a]");
    boutons.forEach((x) => (x.disabled = true));
    if (b.dataset.a !== "retirer") etat.textContent = "En cours…";
    try { await actions[b.dataset.a](); } catch (e) { etat.textContent = e.message; }  // l'action porte sur la saisie affichée
    boutons.forEach((x) => (x.disabled = false));
  }));
  return el;
}
// Redessine la liste ; garde les fiches ouvertes et celles en cours de saisie (pas encore enregistrées)
async function sauvegardesUI(ident, message) {
  const L = $("#sauv-liste");
  const S = (SAUV.donnees = await api("api/sauvegardes"));
  const ouvertes = new Set([...L.children].filter((e) => e.open).map((e) => e.dataset.id));
  const brouillons = [...L.children].filter((e) => e.classList.contains("sauv-fiche") && !e.dataset.id);
  L.innerHTML = `<datalist id="sauv-partages">${S.partages.map((p) => `<option value="${esc(p.chemin)}/linky_tic">`).join("")}</datalist>`
    + (S.destinations.length || brouillons.length ? "" : "<p class=\"note\">Aucune destination : ajoutez-en une ci-dessous.</p>");
  for (const c of S.destinations) {
    const el = ficheSauvegarde(c, ouvertes.has(c.id) || c.id === ident);
    if (c.id === ident && message) el.querySelector(".etat-export").insertAdjacentHTML("afterbegin", `${esc(message)}<br>`);
    L.append(el);
  }
  L.append(...brouillons);
  $("#sauv-aide-montage").innerHTML = S.autonome
    ? "<b>Disque ou dossier</b> : un disque ou un partage déjà monté sur l'hôte (Proxmox) et donné au conteneur avec <code>pct set ID -mp0 /mnt/nas,mp=/mnt/nas</code>."
    : "<b>Disque ou dossier</b> : un disque USB ou un partage déjà ajouté dans <i>Paramètres → Système → Stockage</i> (utilisation Partage), visible dans <code>/share</code>.";
}
const nouvelleSauvegarde = (type) => () => {
  $("#sauv-liste > p")?.remove();
  const el = ficheSauvegarde({ type, actif: true }, true);
  $("#sauv-liste").append(el);
  el.querySelector("[name=nom]").focus();
};
document.querySelectorAll("[data-sauv]").forEach((b) => (b.onclick = nouvelleSauvegarde(b.dataset.sauv)));
const resultatsEnvoi = (l) => l.map((r) => `${r.ok && r.support !== "local" ? "✅" : "⚠️"} <b>${esc(r.nom)}</b>${!r.ok ? ` : ${esc(r.message)}` : r.support === "local" ? " : copié sur le disque local, pas sur un NAS" : " : envoyé"}`).join("<br>");
$("#sauv-tout").onclick = async () => {
  const e = $("#sauv-etat"), b = $("#sauv-tout");
  e.hidden = false; e.textContent = "Export et envoi vers toutes les destinations actives…"; b.disabled = true;
  try {
    const { resultats } = await api("api/sauvegardes/envoyer", { method: "POST" });
    e.innerHTML = resultatsEnvoi(resultats);
    await sauvegardesUI();
  } catch (err) { e.textContent = err.message; }
  b.disabled = false;
};

/* ------------------------------------------------------------ comparatif des offres */
const CP = { res: null, type: "" };
async function comparatifVue(params) {
  const f = $("#f-comparatif");
  $("#cp-msg").textContent = "Calcul…";
  try {
    const q = new URLSearchParams(Object.entries(params || {}).filter(([, v]) => v));
    CP.res = await api(`api/comparatif?${q}`);
  } catch (e) { $("#cp-msg").textContent = e.message; return; }
  $("#cp-msg").textContent = "";
  const r = CP.res, per = r.periode;
  if (!f.debut.value && per.debut) { f.debut.value = per.debut; f.fin.value = per.fin; }
  f.plages.value = r.plages_hc;
  const det = r.plages_hc_detectees;
  $("#cp-plages-detectees").innerHTML = det
    ? (det === r.plages_hc ? `✅ plages lues sur votre compteur` : `Lues sur votre compteur : <b>${esc(det)}</b> <button type="button" class="secondaire" id="cp-utiliser">Utiliser</button>`)
    : "";
  const u = $("#cp-utiliser");
  if (u) u.onclick = () => { f.plages.value = det; f.requestSubmit(); };
  $("#cp-periode").textContent = per.jours ? `${dateFr(per.debut)} → ${dateFr(per.fin)} · ${per.jours} jours · ${nf(per.kwh, 0)} kWh · ${r.puissance} kVA` : "";
  if (!per.jours) {
    $("#cp-tuiles").innerHTML = ""; $("#cp-types").innerHTML = ""; $("#cp-note").textContent = "";
    $("#cp-tableau").innerHTML = "<p class=\"note\">Pas de consommation sur cette période.</p>";
    return;
  }
  const act = r.actuel, best = r.offres[0], n = r.offres.length;
  const signe = (v) => (v > 0 ? "+" : "") + eur(v);
  const tuile = (l, v, s) => `<div class="tuile"><div class="l">${l}</div><div class="v">${v}</div><div class="s">${s}</div></div>`;
  $("#cp-tuiles").innerHTML = [
    act ? tuile("Mon offre actuelle", eur(act.total), `${esc(act.fournisseur)} · ${esc(act.offre)} · <b>${r.rang_actuel}<sup>e</sup> sur ${n}</b> · ${eur(act.par_mois)}/mois`)
        : tuile("Mon offre actuelle", "—", "Appliquez votre offre dans Budget › Mon offre pour la situer"),
    best ? tuile("La moins chère", eur(best.total), `${esc(best.fournisseur)} · ${esc(best.offre)} (${esc(best.type_libelle)})`
      + (act && best !== act ? `<br><span class="moins-cher">${signe(best.ecart)} sur la période, soit ${signe(best.ecart_mois)} par mois</span>` : act ? "<br>C'est votre offre 🎉" : "")) : "",
    r.mensualite && act ? tuile("Mensualité actuelle", eur(r.mensualite), best && best !== act
      ? `Avec la moins chère : <b>${eur(Math.max(0, r.mensualite + best.ecart_mois))}</b>/mois` : "Votre offre est déjà la moins chère") : "",
    tuile("Consommation comparée", `${nf(per.kwh, 0)} <small>kWh</small>`, `${per.jours} jours, ${nf(per.couverture * 100, 0)} % des demi-heures relevées`),
  ].join("");
  const types = [...new Set(r.offres.map((o) => o.type))];
  $("#cp-types").innerHTML = `<button data-t="" class="${CP.type ? "" : "actif"}">Toutes (${n})</button>`
    + types.map((t) => `<button data-t="${t}" class="${CP.type === t ? "actif" : ""}">${esc(r.offres.find((o) => o.type === t).type_libelle)} (${r.offres.filter((o) => o.type === t).length})</button>`).join("");
  $("#cp-types").querySelectorAll("button").forEach((b) => b.onclick = () => { CP.type = b.dataset.t; comparatifVue(lireComparatif()); });
  const lignes = r.offres.filter((o) => !CP.type || o.type === CP.type || o.actuel);
  const ecart = (o, k, suffixe = "") => (!act || o.actuel ? "—" : `<span class="${o[k] < 0 ? "moins-cher" : o[k] > 0 ? "plus-cher" : ""}">${signe(o[k])}${suffixe}</span>`);
  $("#cp-tableau").innerHTML = `<table class="cp"><thead><tr><th>Rang</th><th>Fournisseur</th><th>Offre</th><th>Type</th><th>Abonnement</th>
      <th>Énergie</th><th>Abonnement période</th><th>Total</th><th>Par mois</th><th>Écart période</th><th>Écart / mensualité</th></tr></thead><tbody>`
    + lignes.map((o) => `<tr class="${o.actuel ? "actuel" : ""}">
        <td><span class="rang ${o.rang <= 3 ? "podium" : ""}">${o.rang}</span></td>
        <td>${esc(o.fournisseur)}${o.actuel ? " <b>← mon offre</b>" : ""}</td>
        <td>${o.url ? `<a href="${esc(o.url)}" target="_blank" rel="noopener">${esc(o.offre)}</a>` : esc(o.offre)}${o.approximation ? ` <span title="Approximation : ${esc(o.approximation)}">≈</span>` : ""}</td>
        <td>${esc(o.type_libelle)}</td><td>${eur(o.abonnement_mois)}/mois</td>
        <td>${eur(o.energie)}</td><td>${eur(o.abonnement)}</td><td><b>${eur(o.total)}</b></td><td>${eur(o.par_mois)}</td>
        <td>${ecart(o, "ecart")}</td><td>${ecart(o, "ecart_mois", "/mois")}</td></tr>`).join("")
    + "</tbody></table>";
  const tout = $("#cp-tout"), T = $("#cp-tableau");
  const libTout = () => { tout.textContent = T.classList.contains("court") ? `Voir les ${lignes.length} offres` : "Réduire la liste"; };
  tout.hidden = lignes.length <= 16;
  tout.onclick = () => { T.classList.toggle("court"); libTout(); };
  libTout();
  $("#cp-note").innerHTML = `Prix TTC en vigueur aujourd'hui (catalogue collectif), abonnement à ${r.puissance} kVA, appliqués à la consommation de la période.
    <b>≈</b> : approximation (jours EJP, Flex ou de pointe pris égaux aux jours rouges Tempo ; plages d'heures creuses indiquées ci-dessus pour les offres HC/HP).
    ${r.non_chiffrees ? `${r.non_chiffrees} offre(s) non chiffrée(s) (couleur Tempo inconnue sur une partie de la période).` : ""}
    Les offres sans variante à ${r.puissance} kVA ne sont pas listées.`;
}
function lireComparatif() {
  const f = $("#f-comparatif");
  return { debut: f.debut.value, fin: f.fin.value, plages: f.plages.value };
}
$("#f-comparatif").addEventListener("submit", (ev) => { ev.preventDefault(); comparatifVue(lireComparatif()); });

/* ------------------------------------------------------------ réseau : Tempo, EJP, EcoWatt, carbone, Enedis */
const cap = (s) => (s ? s.charAt(0).toUpperCase() + s.slice(1) : s);
const NIV_EW = ["Production décarbonée", "Pas d'alerte", "Système électrique tendu", "Coupures possibles"];
function maj(src) {
  if (!src) return "";
  const t = src.maj ? `mis à jour ${new Date(src.maj).toLocaleTimeString("fr-FR", { hour: "2-digit", minute: "2-digit" })}` : "";
  return src.erreur ? `<p class="note depasse">Source injoignable${src.maj ? " (dernières données gardées)" : ""} : ${esc(src.erreur)}</p>` : (t ? `<p class="note">${t}</p>` : "");
}
const jourLong = (s) => jourFr(s, { weekday: "long", day: "numeric", month: "long" });
async function reseauVue(actualiser) {
  let r;
  try { r = await api(`api/signaux${actualiser ? "?actualiser=1" : ""}`); } catch (e) { $("#rs-maj").textContent = e.message; return; }
  const S = r.sources || {};
  $("#rs-maj").textContent = "Données publiques lues à la source : RTE (Tempo, jours PP, EcoWatt, éCO2mix), EDF (EJP), Enedis (DataHub).";

  // Synthèse : aujourd'hui et demain pour chaque signal, d'un coup d'œil
  const auj0 = iso(new Date()), dem0 = iso(new Date(Date.now() + 864e5));
  const tp = S.tempo?.donnees, ej = S.ejp?.donnees, pq = S.pp?.donnees, ew = S.ecowatt?.donnees, co = S.carbone?.donnees;
  const pastilleTempo = (c) => (c ? `<span class="pastille ${c}">${LIB[c]}</span>` : `<span class="note">${pasAnnonce()}</span>`);
  const ejpRes = (v) => (v === true ? `<span class="alerte-on">Jour EJP</span>` : v === false ? `<span class="bon">Normal</span>` : `<span class="note">—</span>`);
  const ppRes = (j) => {
    const d = pq?.jours?.find((x) => x.jour === j);
    if (!d) return `<span class="note">—</span>`;
    return d.statut === "pp" ? `<span class="alerte-on">Jour PP</span>` : d.statut === "non_pp" ? `<span class="bon">Normal</span>`
      : d.statut === "hors_pl" ? `<span class="note">Hors période</span>` : `<span class="note">En attente</span>`;
  };
  const ewRes = (j) => {
    const d = ew?.jours?.find((x) => x.jour === j);
    if (!d) return `<span class="note">—</span>`;
    return `<span class="${d.niveau >= 2 ? "alerte-on" : "bon"}">${NIV_EW[d.niveau] || "—"}</span>`;
  };
  $("#rs-resume").innerHTML = `<table><thead><tr><th></th><th>🎨 Tempo</th><th>⚡ EJP</th><th>📍 Jour PP</th><th>🗼 EcoWatt</th><th>🌿 Carbone</th></tr></thead><tbody>
    <tr><th>Aujourd'hui · ${jourCourt()}</th><td>${pastilleTempo(tp?.aujourdhui)}</td><td>${ejpRes(ej?.aujourdhui)}</td><td>${ppRes(auj0)}</td><td>${ewRes(auj0)}</td>
      <td>${co ? `<b>${nf(co.actuel, 0)}</b> g/kWh · ${esc(cap(r.niveau_carbone || ""))}` : "—"}</td></tr>
    <tr><th>Demain · ${jourCourt(1)}</th><td>${pastilleTempo(tp?.demain)}</td><td>${ejpRes(ej?.demain)}</td><td>${ppRes(dem0)}</td><td>${ewRes(dem0)}</td><td></td></tr>
  </tbody></table>`;

  $("#rs-a-venir").hidden = !r.a_venir?.length;
  if (r.a_venir?.length) $("#rs-a-venir").innerHTML = `<h2>📆 Tempo : 14 prochains jours</h2>${joursAVenir(r.a_venir, r.rouges_a_placer)}`;

  // Tempo
  const t = S.tempo?.donnees;
  $("#rs-tempo").innerHTML = `<h2>🎨 Tempo</h2>` + (t ? `<div class="rs-sous">Saison ${esc(t.saison)} · RTE</div>
    <div class="rs-jours">
      <div class="rs-jour"><div class="l">Aujourd'hui · ${jourCourt()}</div><div class="v"><span class="pastille ${t.aujourdhui || ""}">${t.aujourdhui ? LIB[t.aujourdhui] : "—"}</span></div></div>
      <div class="rs-jour"><div class="l">Demain · ${jourCourt(1)}</div><div class="v"><span class="pastille ${t.demain || ""}">${t.demain ? LIB[t.demain] : pasAnnonce()}</span></div></div>
    </div>
    ${[["BLEU", 300], ["BLANC", 43], ["ROUGE", 22]].map(([c, tot]) => {
      const u = t.utilises[c], rest = t.restants[c], total = c === "BLEU" ? u + rest : tot;
      return `<div class="rs-ligne"><span class="t-${c.toLowerCase()}"><b>${LIB[c]}</b></span><span>${u} utilisés · <b>${rest} restants</b> sur ${total}</span></div>
        <div class="rs-barre"><i style="width:${(100 * u) / Math.max(1, total)}%;background:var(--${c.toLowerCase()}-hp)"></i></div>`;
    }).join("")}
    ${t.fin_de_saison ? (() => {
      const f = t.fin_de_saison, ro = f.rouges, bl = f.blancs, un = (p) => (p ? `1 sur ${nf(1 / p, 1)}` : "—");
      return `<div class="rs-fin-saison"><b>D'ici la fin de saison</b>
        <div class="rs-ligne"><span>🔴 ${ro.restants} rouges sur <b>${ro.jours_possibles}</b> jours ouvrés d'ici le ${jourFr(ro.jusquau, { day: "numeric", month: "short" })}</span>
          <span><b>${ro.part != null ? nf(ro.part * 100, 0) : "—"} %</b></span></div>
        <div class="note">Soit environ un jour ouvré ${un(ro.part)}, ${nf(ro.par_semaine, 1)} par semaine${ro.part > 0.5 ? " : la fin d'hiver sera chargée en rouges" : ""}.</div>
        <div class="rs-ligne"><span>⚪ ${bl.restants} blancs sur ${bl.jours_possibles} jours possibles (hors dimanches) d'ici le ${jourFr(bl.jusquau, { day: "numeric", month: "short" })}</span>
          <span>${bl.part != null ? nf(bl.part * 100, 0) : "—"} %</span></div>
        <div class="note">Les blancs tombent surtout en hiver : leur part réelle de novembre à mars est plus élevée.</div></div>`;
    })() : ""}` : `<p class="note">${r.sources?.tempo ? "Tempo indisponible." : "Calendrier fictif en mode démo."}</p>`) + maj(S.tempo);

  // EJP
  const e = S.ejp?.donnees;
  const ejpTxt = (v) => (v === true ? `<span class="pastille ROUGE">Jour EJP</span>` : v === false ? `<span class="pastille">Normal</span>` : "non annoncé");
  $("#rs-ejp").innerHTML = `<h2>⚡ EJP</h2>` + (e ? `<div class="rs-sous">${esc(e.saison.libelle || "Saison EJP")} (1er novembre → 31 mars) · EDF</div>
    <div class="rs-jours">
      <div class="rs-jour"><div class="l">Aujourd'hui · ${jourCourt()}</div><div class="v">${ejpTxt(e.aujourdhui)}</div></div>
      <div class="rs-jour"><div class="l">Demain · ${jourCourt(1)}</div><div class="v">${ejpTxt(e.demain)}</div></div>
    </div>
    ${e.saison.nombre ? `<div class="rs-ligne"><span>Jours EJP tirés</span><span><b>${e.saison.tires}</b> sur ${e.saison.nombre} · <b>${e.saison.restants} restants</b></span></div>
      <div class="rs-barre"><i style="width:${(100 * e.saison.tires) / e.saison.nombre}%;background:var(--rouge-hp)"></i></div>` : ""}
    <p class="note">Derniers jours EJP : ${e.jours_ejp.slice(-6).reverse().map((j) => jourFr(j, { day: "numeric", month: "short" })).join(", ") || "aucun"}.
      Pointe de 7 h à 1 h le lendemain. Ces jours réels servent au comparatif des offres EJP.</p>` : "") + maj(S.ejp);

  // Jours PP (périodes de pointe du mécanisme de capacité)
  const pp = S.pp?.donnees;
  const PP_TXT = { pp: "Jour PP", non_pp: "Non-PP", attente: "En attente", hors_pl: "Hors période" };
  const ppNoms = ["Aujourd'hui", "Demain", "Après-demain"];
  const annoncePp = (p) => {
    if (!p.periode.en_cours) return `Les signaux reprendront le <b>1er novembre</b> (période de livraison du 1er novembre au 31 mars).`;
    const dem = p.jours[1];
    if (dem.statut === "attente") {
      const h = new Date().getHours() + new Date().getMinutes() / 60;
      return `Demain n'est pas encore fixé : un jour PP est annoncé au plus tard <b>${h < 9.5 ? "ce matin à 9 h 30" : "aujourd'hui"}</b>, un jour non-PP <b>ce soir à 19 h</b>.`;
    }
    return dem.statut === "pp" ? `⚠️ <b>Demain est un jour PP</b> : décalez les gros usages hors des heures de pointe.` : `Demain est un jour <b>non-PP</b>.`;
  };
  $("#rs-pp").innerHTML = `<h2>📍 Jours PP (périodes de pointe)</h2>` + (pp ? `<div class="rs-sous">Mécanisme de capacité · RTE · période ${jourFr(pp.periode.debut, { day: "numeric", month: "short", year: "numeric" })} → ${jourFr(pp.periode.fin, { day: "numeric", month: "short", year: "numeric" })}</div>
    <div class="pp-corps"><div>
    <div class="pp-annonce">${annoncePp(pp)}</div>
    <div class="rs-jours trois">${pp.jours.map((d, i) => `<div class="pp-jour pp-${d.statut}"><div class="l note">${ppNoms[i]} · ${jourFr(d.jour, { weekday: "short", day: "numeric", month: "short" })}</div><div class="v">${PP_TXT[d.statut]}</div></div>`).join("")}</div>
    <div class="rs-ligne"><span>Jours PP signalés</span><span><b>${pp.signales}</b> sur 22 · <b>${pp.restants} restants</b></span></div>
    <div class="rs-barre"><i style="width:${(100 * pp.signales) / 22}%;background:var(--erreur)"></i></div>
    <div class="rs-ligne"><span>Dont du 1er novembre au 30 décembre</span><span><b>${pp.avant_31_12}</b> sur 6${pp.restants_avant_31_12 ? ` · encore ${pp.restants_avant_31_12} d'ici le 30/12` : " · quota atteint"}</span></div>
    <div class="rs-barre"><i style="width:${(100 * pp.avant_31_12) / 6}%;background:var(--alerte)"></i></div>
    <p class="note">Jours PP de la saison : ${pp.jours_pp.length ? pp.jours_pp.map((j) => jourFr(j, { weekday: "short", day: "numeric", month: "short" })).join(", ") : "aucun pour l'instant"}.
      ${pp.mis_a_jour_rte ? `Dernière publication RTE : ${new Date(pp.mis_a_jour_rte).toLocaleString("fr-FR", { day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit" })}.` : ""}</p>
    </div>
    <ul class="pp-regles">
      <li><b>22 jours PP</b> par hiver, dont <b>6 avant le 31 décembre</b>, choisis parmi les <b>jours ouvrés</b> du 1er novembre au 31 mars (vacances comprises).</li>
      <li>Annonce habituelle : jour PP en <b>J-2 à midi</b> ou <b>J-1 à 9 h 30</b> ; jour non-PP <b>la veille à 19 h</b>.</li>
      <li>Si EcoWatt est <b>orange ou rouge</b>, un jour PP peut être annoncé dès <b>J-3 à 19 h</b>.</li>
      <li><b>Jamais PP</b> : week-ends, jours fériés, <b>24 et 31 décembre</b>.</li>
      <li>Une fois publié, un jour PP <b>n'est jamais annulé</b>.</li>
    </ul></div>` : "") + maj(S.pp);

  // EcoWatt
  const w = S.ecowatt?.donnees, auj = iso(new Date());
  $("#rs-ecowatt").innerHTML = `<h2>🗼 EcoWatt</h2>` + (w ? `<div class="rs-sous">Signal de RTE · ${w.source === "rte" ? "prévision de l'API EcoWatt (clé RTE)"
      : w.source === "monecowatt" ? `prévision de monecowatt.fr${w.fichier_du ? ` (fichier du ${new Date(w.fichier_du).toLocaleDateString("fr-FR")})` : ""}`
      : "derniers jours publiés (open data) : monecowatt.fr injoignable"}</div>
    ${(w.jours.filter((d) => d.jour >= auj).slice(0, 4).length ? w.jours.filter((d) => d.jour >= auj).slice(0, 4) : w.jours.slice(-4)).map((d) => `<div class="ew-jour ${d.jour === auj ? "auj" : ""}">
      <div class="rs-ligne"><b>${cap(jourLong(d.jour))}</b><span class="${d.niveau >= 2 ? "rs-down" : "rs-up"}" ${d.publie === false ? `title="Aucun signal publié pour ce jour : pas d'alerte, comme sur monecowatt.fr"` : ""}>${NIV_EW[d.niveau] || "—"}${d.publie === false ? " <small>(par défaut)</small>" : ""}</span></div>
      <div class="ew-heures">${d.heures.map((n, h) => `<i class="ew-${n}" title="${h} h : ${NIV_EW[n] || ""}"></i>`).join("")}</div></div>`).join("")}
    <div class="legende"><span><i class="ew-0"></i>Production décarbonée</span><span><i class="ew-1"></i>Pas d'alerte</span><span><i class="ew-2"></i>Système tendu</span><span><i class="ew-3"></i>Coupures possibles</span></div>` : "") + maj(S.ecowatt);

  // Carbone
  const c = S.carbone?.donnees;
  if (c && c.points?.length) {
    const niveaux = ["très faible", "faible", "moyen", "élevé", "très élevé"], couleurs = ["#1f9e6e", "#9bd31f", "#d6b11f", "#e07b39", "#d64545"];
    const k = niveaux.indexOf(r.niveau_carbone);
    const heures = {};
    for (const p of c.points) { const h = p.instant.slice(0, 13); (heures[h] = heures[h] || []).push(p.co2); }
    const moy = Object.values(heures).map((l) => l.reduce((a, b) => a + b, 0) / l.length), max = Math.max(...moy);
    const maison = r.conso_aujourdhui !== null ? r.conso_aujourdhui * c.moyenne : null;
    const hm = (s) => new Date(s).toLocaleTimeString("fr-FR", { hour: "2-digit", minute: "2-digit" });
    $("#rs-carbone").innerHTML = `<h2>🌿 Intensité carbone</h2><div class="rs-sous">Électricité du réseau français · RTE éCO2mix</div>
      <div class="rs-ligne"><span><span class="co2-v">${nf(c.actuel, 0)}</span> gCO₂eq/kWh</span><b style="color:${couleurs[k] || "inherit"}">${cap(r.niveau_carbone || "")}</b></div>
      <div class="co2-echelle">${couleurs.map((col, i) => `<i class="${i === k ? "on" : ""}" style="background:${col}"></i>`).join("")}</div>
      <div class="rs-ligne"><span>Bas carbone (nucléaire, renouvelables)</span><span>Fossiles</span></div>
      <div class="rs-barre"><i style="width:${100 - (c.fossile_pct || 0)}%;background:var(--ok)"></i></div>
      <div class="rs-ligne"><b>${nf(100 - (c.fossile_pct || 0), 1)} %</b><b>${nf(c.fossile_pct, 1)} %</b></div>
      <div class="rs-jours" style="margin-top:12px">
        <div class="rs-jour"><div class="l">Plus bas sur 24 h</div><div class="v">${nf(c.min.co2, 0)} <small>g/kWh</small></div><div class="note">à ${hm(c.min.instant)}</div></div>
        <div class="rs-jour"><div class="l">Plus haut sur 24 h</div><div class="v">${nf(c.max.co2, 0)} <small>g/kWh</small></div><div class="note">à ${hm(c.max.instant)}</div></div>
        ${maison !== null ? `<div class="rs-jour"><div class="l">CO₂ de la maison aujourd'hui</div><div class="v">${nf(maison, 0)} <small>g</small></div><div class="note">${nf(r.conso_aujourdhui, 1)} kWh × ${nf(c.moyenne, 0)} g/kWh</div></div>` : ""}
      </div>
      <div class="rs-ligne note"><span>24 dernières heures, moyenne par heure</span><span>${nf(c.moyenne, 0)} g/kWh en moyenne</span></div>
      <div class="co2-barres">${moy.map((v) => `<i style="height:${(100 * v) / max}%" title="${nf(v, 0)} g/kWh"></i>`).join("")}</div>
      <p class="note">Plus la barre est basse, plus l'électricité du réseau est bas carbone : un bon moment pour lancer les gros appareils.</p>` + maj(S.carbone);
  } else $("#rs-carbone").innerHTML = `<h2>🌿 Intensité carbone</h2>` + maj(S.carbone);

  // Enedis
  const n = S.enedis?.donnees;
  $("#rs-enedis").innerHTML = `<h2>🏛️ État des services Enedis</h2><div class="rs-sous">Data Connect, API de production · ${n ? `${n.en_service}/${n.total} en service` : ""}</div>` + (n ? `
    <div class="rs-ok ${n.en_service < n.total ? "rs-ko" : ""}">${n.en_service < n.total ? `⚠️ Incident Enedis : ${n.total - n.en_service} service(s) indisponible(s)` : "✅ Tous les services sont en service."}</div>
    <div class="rs-services">${n.services.map((x) => `<div><span>${esc(x.nom)}<small>${esc(x.message)}</small></span><span class="${x.statut === "up" ? "rs-up" : "rs-down"}">${x.statut === "up" ? "En service" : "Indisponible"}</span></div>`).join("")}</div>
    <p class="note"><a href="${esc(n.page)}" target="_blank" rel="noopener">Page Enedis DataHub</a> · Linky TIC lit le compteur directement : un incident Enedis ne l'empêche pas de fonctionner.</p>` : "") + maj(S.enedis);
}
$("#rs-actualiser").onclick = () => reseauVue(true);

/* ------------------------------------------------------------ export MQTT */
async function mqttUI() {
  const c = await api("api/mqtt");
  const f = $("#f-mqtt");
  for (const k of ["hote", "port", "utilisateur", "prefixe", "prefixe_decouverte", "qos", "intervalle"]) f[k].value = c[k] ?? "";
  for (const k of ["broker_ha", "tls", "retain", "decouverte", "actif"]) f[k].checked = !!c[k];
  f.mot_de_passe.value = "";
  f.mot_de_passe.placeholder = c.mot_de_passe ? "enregistré (inchangé si vide)" : "";
  if (ETAT?.autonome) {  // hors Home Assistant OS : pas de Supervisor, donc pas de broker fourni automatiquement
    f.broker_ha.checked = false;
    f.broker_ha.disabled = true;
  }
  majChampsMqtt();
  $("#mq-exemple").textContent = `${c.prefixe}/${c.prm || "<PRM>"}/consommation/hier`;
  const prm = c.prm || "<PRM>";
  $("#mq-pont").innerHTML = c.broker_ha
    ? "Les entités apparaissent dans <b>Appareils et services → MQTT</b>, appareil « Linky TIC »."
    : `Broker externe : si Home Assistant le reçoit par un pont Mosquitto (<code>bridge.conf</code>), ajoutez-y :<br>
       <code>topic ${esc(c.prefixe)}/${prm}/# in 0</code><br><code>topic ${esc(c.prefixe_decouverte)}/+/linky_tic_${prm}/+/config in 0</code>`;
  const d = c.dernier;
  $("#mq-etat").textContent = c.actif ? `Actif · toutes les ${c.intervalle} min` : "Inactif";
  $("#mq-statut").innerHTML = (d ? `Dernière publication : <b>${new Date(d.le).toLocaleString("fr-FR")}</b> · ${d.messages} messages sur ${esc(d.broker)}${d.entites ? ` · ${d.entites} entités Home Assistant${d.decouverte_publiee === false ? " (découverte inchangée, non renvoyée)" : ""}` : ""}` : "Aucune publication pour l'instant.")
    + (c.erreur ? `<br><span class="depasse">Dernière erreur : ${esc(c.erreur)}</span>` : "")
    + (c.actif && c.doublon ? `<br><span class="depasse">${esc(texteDoublon(c.doublon))}</span>` : "");
}
function majChampsMqtt() {
  const f = $("#f-mqtt"), auto = f.broker_ha.checked;
  for (const k of ["hote", "port", "utilisateur", "mot_de_passe", "tls"]) f[k].disabled = auto;
}
$("#f-mqtt").broker_ha.onchange = majChampsMqtt;
function lireMqtt() {
  const f = $("#f-mqtt");
  return { hote: f.hote.value, port: f.port.value, utilisateur: f.utilisateur.value, mot_de_passe: f.mot_de_passe.value,
    prefixe: f.prefixe.value, qos: f.qos.value, intervalle: f.intervalle.value,
    prefixe_decouverte: f.prefixe_decouverte.value, decouverte: f.decouverte.checked,
    broker_ha: f.broker_ha.checked, tls: f.tls.checked, retain: f.retain.checked, actif: f.actif.checked };
}
const postMqtt = (o) => ({ method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(o) });
/* Capteurs Home Assistant : aucun, MQTT, direct (API) ou YAML */
let CH = null;
const chMode = () => $("#ch-modes input:checked")?.value || "aucun";
function capteursAfficher() {
  const m = chMode();
  $("#ch-yaml-bloc").hidden = m !== "yaml";
  $("#ch-prefixe-l").hidden = $("#ch-prefixe-aide").hidden = !["rest", "yaml"].includes(m);
}
async function capteursUI() {
  CH = await api("api/capteurs");
  const i = $(`#ch-modes input[value="${CH.mode}"]`);
  if (i) i.checked = true;
  $("#ch-prefixe").value = CH.prefixe;
  $("#ch-yaml").textContent = CH.yaml;
  $("#ch-etat").textContent = CH.mode === "rest" && CH.dernier ? `${CH.nombre} capteurs · mis à jour à ${heureFr(CH.dernier)}` : "";
  const l = [];
  if (CH.erreur) l.push(`<span class="hausse">Échec : ${esc(CH.erreur)}</span>`);
  if (CH.mode === "rest" && CH.ignores.length) l.push(`${CH.ignores.length} capteur(s) laissé(s) de côté, car une autre intégration fournit déjà le même nom : ${CH.ignores.map((e) => `<code>${esc(e)}</code>`).join(" ")}`);
  $("#ch-statut").innerHTML = l.join("<br>");
  $("#ch-statut").hidden = !l.length;
  capteursAfficher();
}
document.querySelectorAll("#ch-modes input").forEach((i) => i.onchange = capteursAfficher);
$("#ch-enregistrer").onclick = async () => {
  const s = $("#ch-statut"), b = $("#ch-enregistrer"), m = chMode();
  if (CH && CH.mode !== m && ["mqtt", "rest"].includes(CH.mode) && !confirm("Les capteurs du mode actuel seront retirés de Home Assistant. Continuer ?")) return;
  s.hidden = false; s.textContent = "Changement en cours…"; b.disabled = true;
  try {
    const r = await api("api/capteurs", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ mode: m, prefixe: $("#ch-prefixe").value }) });
    if (r.ok) { await capteursUI(); mqttUI().catch(() => {}); }
    const plus = r.ok ? s.innerHTML : "";
    s.hidden = false;
    s.innerHTML = `<span class="${r.ok ? "baisse" : "hausse"}">${esc(r.message)}</span>${plus ? `<br>${plus}` : ""}`;
  } catch (e) { s.textContent = e.message; } finally { b.disabled = false; }
};
$("#ch-copier").onclick = async () => {
  try { await navigator.clipboard.writeText($("#ch-yaml").textContent); $("#ch-copie").textContent = "Copié."; }
  catch (e) {  // page sans HTTPS : pas d'accès au presse-papiers, le texte est sélectionné
    getSelection().selectAllChildren($("#ch-yaml")); $("#ch-copie").textContent = "Texte sélectionné : Ctrl + C pour copier.";
  }
};

$("#mq-enregistrer").onclick = async () => {
  try { await api("api/mqtt", postMqtt(lireMqtt())); await mqttUI(); $("#mq-statut").insertAdjacentHTML("afterbegin", "Enregistré.<br>"); }
  catch (e) { $("#mq-statut").textContent = e.message; }
};
$("#mq-tester").onclick = async () => {
  await api("api/mqtt", postMqtt(lireMqtt()));
  $("#mq-statut").textContent = "Connexion…";
  const r = await api("api/mqtt/tester", { method: "POST" });
  $("#mq-statut").textContent = r.message;
};
$("#mq-publier").onclick = async () => {
  await api("api/mqtt", postMqtt(lireMqtt()));
  $("#mq-statut").textContent = "Publication…";
  const r = await api("api/mqtt/publier", { method: "POST" });
  if (r.ok) { await mqttUI(); messagesMqtt(); } else $("#mq-statut").textContent = r.message;
};
async function messagesMqtt() {
  $("#mq-messages").innerHTML = "<p class=\"note\">Lecture du broker…</p>";
  const r = await api("api/mqtt/messages");
  if (!r.ok) { $("#mq-messages").innerHTML = `<p class="note depasse">${esc(r.message)}</p>`; return; }
  const cats = {};
  for (const m of r.messages) (cats[m.categorie] = cats[m.categorie] || []).push(m);
  const joli = (t) => { try { return JSON.stringify(JSON.parse(t), null, 1); } catch (e) { return t; } };
  $("#mq-messages").innerHTML = `<p class="note">✅ Connecté · broker ${esc(r.broker)} · ${r.messages.length} message(s) lus</p>`
    + (Object.keys(cats).length ? Object.entries(cats).map(([c, l]) => `<details class="mq-cat"><summary>${esc(c)}<span class="compte">${l.length}</span></summary>`
      + l.map((m) => `<div class="mq-msg"><code>${esc(m.topic)}</code> <span class="note">${m.taille} octets</span><pre>${esc(joli(m.charge))}</pre></div>`).join("") + "</details>").join("")
      : "<p class=\"note\">Aucun message sous ce préfixe : activez l'export ou cliquez sur « Publier maintenant ».</p>");
}
$("#mq-lire").onclick = messagesMqtt;

// Page initiale (lien direct #/tempo, ou #reseau et #comparatif des anciens liens) : à la fin du script, une fois toutes les déclarations chargées
const ongletInitial = location.hash.replace(/^#\/?/, "");  // « #/reseau », ou « #reseau » des anciens liens
// Hors Home Assistant OS et pas encore configuré : l'assistant de la page Configuration passe avant tout le reste
const aConfigurer = () => ETAT && ETAT.autonome && ETAT.configure === false && !ETAT.mode_demo;
etatPret.then(() => ouvrir(aConfigurer() ? "config" : pageDe(ongletInitial) ? ongletInitial : "accueil"));
