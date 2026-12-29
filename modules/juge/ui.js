/* Module Juge de Merly : trie les offres, les note par des règles, apprend des oui et des non.
   Les notes restent en mémoire et dans les réglages du module : rien n'est écrit dans les offres.
   Tout texte affiché passe par esc ; les clics passent par data-a / data-x, jamais par du code construit. */
(() => {
const M = MerlyModules, ID = "juge", esc = s => M.esc(s == null ? "" : String(s)).replace(/'/g, "&#39;"), $ = s => document.querySelector(s);
const CSS = ".ju-badge{font:11px var(--mono);white-space:nowrap;background:var(--bec);color:var(--ink);border-radius:99px;padding:1px 7px}\n.ju-chif{display:flex;gap:14px;flex-wrap:wrap}\n.ju-chif>div{flex:1;min-width:150px;border:1px solid var(--line);border-radius:14px;padding:14px 18px;background:#fff;cursor:pointer}\n.ju-chif>div.on{box-shadow:inset 0 0 0 2px var(--ink)}\n.ju-chif b{display:block;font:400 40px/1 var(--serif);margin-bottom:4px}\n.ju-chif .k{font-size:13px}\n.ju-pts{display:flex;gap:3px;flex-wrap:wrap;margin:10px 0 2px}\n.ju-pts i{width:9px;height:9px;border-radius:50%;background:var(--hair)}\n.ju-pts i.on{background:var(--ink)}\n.ju-row{display:grid;grid-template-columns:44px 1fr auto;gap:2px 14px;align-items:center;padding:10px 0;border-top:1px solid var(--line)}\n.ju-row:first-child{border-top:0}\n.ju-row .hex,.ju-row .cube-vide{width:40px;height:44px;grid-row:span 2}\n.ju-row .t{font-weight:500}\n.ju-row .k{grid-column:2/3}\n.ju-row .dr{grid-row:span 2;display:flex;gap:8px;align-items:center}\n.ju-row.deux{grid-template-columns:44px 18px 44px 1fr auto}\n.ju-row.deux .fl{color:var(--mute);grid-row:span 2;text-align:center}\n.ju-row.deux .k{grid-column:4/5}\n.ju-cit{font-style:italic;color:var(--ink);background:#f6f6f3;border-radius:6px;padding:1px 6px}\n.ju-chip{display:inline-flex;align-items:center;gap:6px;padding:4px 11px;border-radius:99px;font-size:12.5px;background:#f3f3f1;white-space:nowrap}\n.ju-chip.plus{background:#e8f3e8}.ju-chip.moins{background:#fbe9e7}\n.ju-chip a{cursor:pointer;opacity:.55}\n.ju-chips{display:flex;flex-wrap:wrap;gap:6px}\n.ju-cat{display:flex;align-items:center;gap:10px;margin:0 0 4px}\n.ju-cat .so-ico{width:26px;height:26px}\n.ju-com{margin-top:8px;display:flex;gap:8px}\n.ju-com input,.ju-in{flex:1;border:1px solid var(--hair);border-radius:99px;padding:7px 14px;font:inherit;font-size:13px;background:#fff}\n.ju-lien{font-size:12.5px;text-decoration:underline;cursor:pointer;color:var(--mute)}\n.ju-lien:hover{color:var(--ink)}\n.ju-envoi label{display:flex;gap:10px;align-items:flex-start;padding:7px 0;font-size:14px}\n.ju-envoi label input{margin-top:3px}\n.ju-roue{width:18px;height:18px;border-radius:50%;border:2px solid var(--hair);border-top-color:var(--ink);animation:juR .8s linear infinite;display:inline-block;vertical-align:middle}\n@keyframes juR{to{transform:rotate(360deg)}}\n.ju-pq{margin-top:18px;padding:12px 16px;border-radius:14px;background:#f6f6f3;border:1px solid var(--line)}.ju-pq h4{margin:0 0 6px;font:500 13px var(--mono);color:var(--mute)}.ju-pq .bas{display:flex;justify-content:flex-end;margin-top:4px}\n.ju-pq input{flex:1;border:0;background:transparent;font:inherit;font-size:13.5px;outline:none;min-width:120px}\n.ju-pq .k{font-size:12px;color:var(--mute);white-space:nowrap}\n.ju-pq kbd{font:10.5px var(--mono);border:1px solid var(--hair);border-bottom-width:2px;border-radius:4px;padding:0 4px;background:#fff}\n[data-tip]{position:relative;cursor:help}\n[data-tip]:hover::after{content:attr(data-tip);position:absolute;left:0;top:calc(100% + 6px);z-index:30;width:250px;background:var(--ink);color:#fff;font:400 12.5px/1.45 \"Inter\",system-ui,sans-serif;padding:9px 12px;border-radius:10px;white-space:normal;box-shadow:0 8px 24px rgba(0,0,0,.2)}\n.ju-mod{position:fixed;inset:0;z-index:980;background:rgba(11,11,11,.35);display:grid;place-items:center;padding:30px}\n.ju-mod>div{background:#fff;border-radius:18px;width:min(760px,100%);max-height:88vh;overflow:auto;padding:26px 30px;box-shadow:0 20px 60px rgba(0,0,0,.25);position:relative}\n.ju-mod .x{position:absolute;right:16px;top:14px;font-size:20px;color:var(--mute);cursor:pointer}\n.ju-mod .f-hd{grid-template-columns:84px 1fr}\n.ju-desc{font-size:14px;line-height:1.6;color:var(--g1);white-space:pre-line}\n.ju-dec{font-size:11.5px;padding:2px 9px;border-radius:99px;background:#f3f3f1;white-space:nowrap}\n.ju-dec.non{background:#fbe9e7}.ju-dec.oui{background:#e8f3e8}\n.ju-rem{font-size:12.5px}\n.ju-rem.bien{color:#2f7d32}.ju-rem.mal{color:#b3261e}\n.ju-row.clic{cursor:pointer;border-radius:10px}.ju-row.clic:hover{background:#fafaf8}\n.ju-envoi .sous{margin-left:28px;border-left:2px solid var(--line);padding-left:14px}\n.ju-envoi .sous label{font-size:13.5px;padding:5px 0}\n.ju-envoi textarea{width:100%;min-height:150px;border:1px solid var(--hair);border-radius:12px;padding:12px 14px;font:inherit;font-size:14px;resize:vertical;margin-top:4px}\n.ju-fixe{display:flex;gap:10px;align-items:center;font-size:13.5px;padding:8px 0;color:var(--mute)}\n.ju-sens{display:inline-grid;place-items:center;width:24px;height:24px;border-radius:50%;font-size:13px;font-weight:600}\n.ju-sens.oui{background:#e8f3e8;color:#2f7d32}.ju-sens.non{background:#fbe9e7;color:#b3261e}\n.ju-vs{display:inline-flex;align-items:center;gap:6px}\n.ju-bil>div{cursor:default}.ju-bil b{margin:6px 0 2px}\n.ju-pq textarea{display:block;width:100%;box-sizing:border-box;border:0;background:transparent;font:inherit;font-size:14px;outline:none;resize:none;overflow:hidden;min-height:24px;line-height:1.5}\n.ju-entl{display:flex;align-items:center;gap:10px;margin-top:8px}\n.ju-entb{display:inline-flex;gap:4px;padding:3px;border-radius:99px;background:#f4f4f1}\n.ju-entb button{width:30px;height:30px;border-radius:50%;display:grid;place-items:center;color:#9a9a94;transition:background .15s,color .15s,transform .1s}\n.ju-entb button svg{width:17px;height:17px}\n.ju-entb button:hover{background:#fff;color:var(--ink);box-shadow:0 1px 3px rgba(0,0,0,.12)}\n.ju-entb button:active{transform:scale(.92)}\n.ju-entb button.fav{background:#fff;color:#d99a00;box-shadow:0 1px 3px rgba(0,0,0,.12)}\n.ju-entb button.noir{background:#fff;color:#c0392b;box-shadow:0 1px 3px rgba(0,0,0,.12)}\n.ju-entb button[data-tip]:hover::after{width:auto;white-space:nowrap;left:50%;transform:translateX(-50%)}\n.ju-envs{margin:10px 0 8px;border:1px solid var(--line);border-radius:12px;padding:10px 12px;background:#fcfcfa}\n.ju-ecat{border-top:1px solid var(--line)}.ju-ecat:first-of-type{border-top:0}\n.ju-ecat .h{display:flex;align-items:center;gap:8px;padding:9px 2px;cursor:pointer}\nbody:not(.m-juge) .mod-juge{display:none!important}\n.ju-note{font-size:13px;background:#fff8e1;border-radius:10px;padding:10px 14px;margin-top:14px}\n.ju-ec{margin-top:14px;padding:12px 16px;border-radius:14px;background:#fbe9e7;font-size:13.5px;display:flex;gap:12px;align-items:center;justify-content:space-between}\n.ju-ec button{background:#fff;border-radius:99px;padding:6px 14px;font-size:13px;white-space:nowrap}\n.so-plein .ju-row button.bt{flex:none}\n.ju-aide{font-size:13px;background:#fff8e1;border-radius:10px;padding:8px 12px}\n.jv-cond{display:flex;flex-wrap:wrap;gap:6px 16px;font-size:13px;color:var(--g1);margin-bottom:8px}\n.jv-cond span b{font-weight:500;color:var(--ink)}\n.jv-a{border-bottom:1px solid var(--line)}\n.jv-a .crit{border-bottom:0;cursor:pointer;grid-template-columns:120px 1fr 86px}\n.jv-a .crit:hover .n{text-decoration:underline;text-underline-offset:3px}\n.jv-a .crit:focus-visible{outline:2px solid var(--ink);outline-offset:2px;border-radius:8px}\n.jv-a .crit .p{white-space:nowrap}.jv-a .crit .p.jv-cr{font:400 12px var(--mono)}\n.jv-d{padding:0 0 14px 138px;display:grid;gap:7px}.jv-d[hidden]{display:none}\n.jv-s{display:grid;grid-template-columns:18px 1fr;gap:8px;font-size:13px;line-height:1.45}\n.jv-s>i{font-style:normal;font-weight:600;text-align:center;color:var(--mute)}\n.jv-s.p>i{color:#2f7d32}.jv-s.m>i{color:#b3261e}\n.jv-s q{color:var(--mute);font-style:italic}\n.jv-imp{margin-top:12px;font-size:12.5px;color:var(--mute)}\n.ju-nav .so-it{display:block!important;text-align:left}.ju-nav .so-it>span{display:block}.ju-nav .so-it>.ju-badge{float:right}\n.jv-g{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:4px 16px;align-items:center}\n.jv-g .k{line-height:1.5}.jv-l{grid-column:1/3}\n.jv-pl{grid-column:1/3;display:flex;flex-wrap:wrap;gap:6px;margin-top:8px;align-items:center}\n.jv-pl button{border:0;font:inherit;font-size:12.5px;padding:5px 12px;border-radius:99px;background:#f3f3f1;color:var(--ink);cursor:pointer}\n.jv-pl button.on{background:var(--ink);color:#fff}\n.jv-f input{border:1px solid var(--hair);border-radius:99px;padding:5px 12px;font:inherit;font-size:13px;background:#fff;color:var(--ink);min-width:0}\n.jv-f{grid-column:1/3;display:flex;flex-wrap:wrap;gap:8px;align-items:center;font-size:13px;margin-top:6px}\n.jv-ap{display:grid;grid-template-columns:110px 1fr;gap:6px 14px;font-size:13.5px;align-items:center}\n.jv-ap .b{height:8px;border-radius:9px;background:var(--fog);overflow:hidden}.jv-ap .b i{display:block;height:100%;background:var(--ink);border-radius:9px}\n.jv-oui{display:flex;gap:6px;flex-wrap:wrap;align-items:center;justify-content:flex-end}\n.jv-tri{position:fixed;left:50%;top:50%;transform:translate(-50%,-50%);z-index:900;background:#fff;color:var(--ink);border-radius:18px;padding:24px 28px;width:min(420px,90vw);box-sizing:border-box;box-shadow:0 20px 60px rgba(0,0,0,.25)}\n.jv-tri h3{font:400 23px var(--serif);margin:0 0 4px}.jv-tri .b{height:6px;border-radius:9px;background:var(--fog);margin:14px 0 8px;overflow:hidden}.jv-tri .b i{display:block;height:100%;width:0;background:var(--ink);transition:width .2s}\n.jv-tri .k{font-size:13px;color:var(--mute)}\n@media(max-width:1100px){.jv-d{padding-left:0}}\n@media(max-width:1000px){.jv-g{grid-template-columns:minmax(0,1fr)}.jv-g>*{grid-column:1/2}.jv-g .so-seg{justify-self:start}}\n";
const CSS2 = `.ju-gr{display:flex;align-items:baseline;gap:4px 10px;flex-wrap:wrap;width:100%;box-sizing:border-box;padding:14px 18px;border:0;border-bottom:1px solid var(--line);background:none;font:inherit;text-align:left;cursor:pointer;color:var(--ink)}
.ju-gr:hover{background:var(--fog)}.ju-gr:focus-visible,.ju-exp:focus-visible{outline:2px solid var(--ink);outline-offset:-2px}
.ju-gr b{font:500 15.5px/1.25 var(--serif)}.ju-gr .fl{margin-left:auto;color:var(--mute)}.ju-gr .k{flex-basis:100%;font-size:12.5px;color:var(--mute)}
#lignes .l.ju-plie{display:none}
.ju-xl{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:1px 12px;align-items:center;padding:12px 18px;border-bottom:1px solid var(--line);cursor:pointer}
.ju-xl:hover{background:var(--fog)}.ju-xl .t{font:500 15px/1.25 var(--serif);overflow-wrap:anywhere}.ju-xl .k{grid-column:1/2;font-size:12.5px;color:var(--mute)}.ju-xl button{grid-column:2/3;grid-row:1/3}
.ju-exp{border:0;background:none;padding:0;margin:6px 0 0;font:inherit;font-size:12.5px;color:var(--mute);cursor:pointer}.f-url+.ju-exp{margin-left:14px;padding-left:14px;border-left:1px solid var(--line)}
@container (max-width:640px){.f-url+.ju-exp{display:block;margin-left:0;padding-left:0;border-left:0}}
.ju-exp:hover{color:var(--ink);text-decoration:underline;text-underline-offset:3px}
.jv-q{position:fixed;right:22px;bottom:116px;z-index:890;background:#fff;color:var(--ink);border-radius:18px;padding:20px 22px;width:min(350px,calc(100vw - 44px));box-sizing:border-box;box-shadow:0 20px 60px rgba(0,0,0,.25)}
.jv-q h3{font:400 23px var(--serif);margin:0 24px 6px 0}.jv-q .k{font-size:13px;color:var(--mute);line-height:1.45}.jv-q input{display:block;width:100%;box-sizing:border-box;margin:12px 0;border:1px solid var(--hair);border-radius:99px;padding:8px 14px;font:inherit;font-size:14px;background:#fff;color:var(--ink)}
.jv-q .bas{display:flex;gap:8px;justify-content:flex-end}.jv-q .x{position:absolute;right:14px;top:12px;border:0;background:none;font-size:20px;line-height:1;color:var(--mute);cursor:pointer}
.jv-m+.jv-m{margin-top:16px;padding-top:14px;border-top:1px solid var(--line)}.jv-m>.k{margin-bottom:8px}.jv-m .ju-chip a{padding:0 2px}.jv-m .ju-chip a:focus-visible{outline:2px solid var(--ink);border-radius:4px}
`;
const WIN = /Windows/i.test(navigator.userAgent), ENV_MAX = 10;
const ic = d => `<svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">${d}</svg>`;
const BAL = '<path d="M8 2v12M4 14h8M3 5h10M3 5l-2 4h4zM13 5l-2 4h4z"/>';
const MOTS = "mots:appris", NOMS = { rap: "Rapport pro", sal: "Salaire", ent: "Entreprise", car: "Carrière", per: "Perso" }, NIV = ["Ne compte pas", "Un peu", "Moyen", "Beaucoup"];
const DESC = { rap: "Les missions, ton type d'expérience et ton diplôme, comparés à ce que tu cherches. Le titre n'est qu'un indice.",
  sal: "L'écart avec ce que tu vises, avantages compris. Non indiqué : « à creuser », sans baisser la note.",
  ent: "Le secteur, la taille et la stabilité, d'après l'annonce, plus tes favorites.",
  car: "Ce que le poste t'apporte pour la suite : apprendre, évoluer, prendre des responsabilités.",
  per: "Le lieu, puis les détails qui comptent pour toi." };
/* les quatre dernières viennent d'anciens réglages « Rédhibitoire » : elles n'existent que chez les personnes qui les avaient */
const CONDS = { contrat: "Contrat", exp: "Expérience", dip: "Diplôme", permis: "Permis", langue: "Langue de l'annonce", dates: "Dates et durée",
  metier: "Rester dans tes métiers", distance: "Distance", salaire: "Salaire visé", horaires: "Horaires" }, HERITEES = ["metier", "distance", "salaire", "horaires"];
const CONTRATS = ["CDI", "CDD", "Saisonnier", "Intérim", "Alternance", "Stage"], DIPLOMES = ["CAP", "BEP", "Bac", "Bac pro", "BTS", "Licence", "Master"];
const PERMIS = ["Permis B", "Permis BE", "Permis C", "Permis CE", "CACES", "Certiphyto", "Habilitation électrique"];
const LANGUES = { fr: "français", en: "anglais", de: "allemand", es: "espagnol", it: "italien", pt: "portugais", nl: "néerlandais" };
const ENV_COURT = ["Autonomie", "Petite équipe", "Télétravail", "Horaires réguliers", "Contact client", "Travail dehors", "Rythme calme", "Bouger, se déplacer"];
const ENV_CAT = { "Le contenu du travail": ["Manuel, concret", "Technique", "Créativité", "Résoudre des problèmes", "Automatisation", "Nouveauté", "Variété des tâches", "Travail de précision", "Chiffres, analyse", "Informatique, outils"],
  "La façon de travailler": ["Autonomie", "Responsabilités", "Prise d'initiative", "Horaires réguliers", "Rythme calme", "Rythme soutenu", "Télétravail", "Bouger, se déplacer", "Organisation, rigueur", "Polyvalence"],
  "Les gens": ["Travail d'équipe", "Contact client", "Petite équipe", "Grande entreprise", "Transmettre, former", "Encadrer une équipe", "Travailler seul", "Ambiance familiale"],
  "Le cadre": ["Travail dehors", "Nature, vigne", "Atelier", "Bureau", "Saisonnier", "Près de chez moi", "International"],
  "Apprendre et évoluer": ["Apprendre", "Se former", "Évoluer vite", "Stabilité", "Monter en compétences"],
  "Le sens": ["Utile aux autres", "Écologie, bio", "Produit local", "Savoir-faire, artisanat", "Qualité avant tout"] };

const J = { auto: true, autoKo: false, ouv: { rap: 1 }, constat: null, envTout: false, vue: "asp", e: null, v: {}, triVu: "gardees", triOuv: null, enc: null, calc: false, ap: null, apL: null, compris: null, mots: null, motsTout: {}, grp: {}, envQ: "", envCat: null, com: {}, ville: null, max: 30, err: "", retour: "", inc: { r: 1, n: 1, c: 0 } };
const pl = (n, m) => `${n.toLocaleString("fr-FR")} ${m}${n > 1 ? "s" : ""}`;
const jour = t => { const d = new Date(t); return isNaN(d) ? "" : d.toDateString() === new Date().toDateString() ? "aujourd'hui" : d.toLocaleDateString("fr-FR", { day: "numeric", month: "short" }); };
const ouverte = () => { const c = $(".cols"), b = $('.side .it[data-v="juge"]'); return !!(c && c.classList.contains("en-page") && b && b.classList.contains("on")); };

/* Un appel à la fois : le côté Python relit et réécrit les mêmes réglages. */
let file = Promise.resolve();
const suite = f => { const p = file.then(f); file = p.catch(() => {}); return p; };
const appel = (f, ...a) => suite(async () => { const r = await M.appeler(ID, f, ...a); if (!r || r.erreur) throw new Error((r && r.erreur) || "Le Juge n'a pas répondu."); return r.ok; });
const ecrire = (k, v) => suite(() => M.ecrire(ID, k, v));
const rate = e => { console.error(e); toast("Le Juge a eu un souci : " + (e.message || e)); };

/* ---------- les notes, posées sur les offres en mémoire seulement ---------- */
const vraies = () => TOUT.filter(o => !o.exemple);
const traitee = o => o.statut === "non" || (o.et || 0) >= 1 || !!o.fin;
const triee = o => !!(J.e && J.e.tri && J.e.tri.vus && J.e.tri.vus[o.id]);
const aTrier = () => vraies().filter(o => !traitee(o) && !triee(o));
/* « Expirée » : l'annonce n'est plus en ligne. Gardé dans les réglages du Juge, comme les offres remises ; ce n'est ni un oui ni un non */
const expiree = o => !o.exemple && !!(J.e && J.e.exp && J.e.exp[o.id]);
/* « À vérifier » : une offre à voir dont le Juge n'a pas compris le métier */
const aVerif = o => !o.exemple && !traitee(o) && !expiree(o) && triee(o) && !!(J.v[o.id] && J.v[o.id].verif) && !J.v[o.id].ec;
const ecartee = o => !o.exemple && !expiree(o) && !traitee(o) && triee(o) && !!(J.v[o.id] && J.v[o.id].ec);
function poser() { for (const o of TOUT) { if (o.exemple) continue; const v = triee(o) || traitee(o) ? J.v[o.id] : null; o.n = v ? v.n : null; o.a = null; /* les cinq aspects sont dessinés ici (aspects), pas par Merly */ o.rq = v ? v.rq : []; } }
const nu = o => o && !o.exemple ? Object.assign({}, o, { n: null, a: null, rq: [] }) : o;
async function noter(ids) { Object.assign(J.v, await appel("juger", ids || null)); poser(); }
/* un « pourquoi » tapé mais pas encore écrit dans la base reste celui qu'on montre */
async function recharger() { const e = await appel("etat"); Object.assign(e.pq, enVol, enAttente); J.e = e; }
/* ce que la fiche ouverte montre du Juge : redessinée après un tri seulement si ça a changé, et si on n'y écrit pas */
let ficheVue = null;
const vuDe = o => o && !o.exemple ? JSON.stringify([o.id, o.n, J.v[o.id], triee(o) || traitee(o), ecartee(o)]) : null;
function afficher() { poser();
  if (M.rafraichir) { if ($(".cols").classList.contains("en-page")) compteurs(); else { M.rafraichir(); if (vuDe(LISTE[SEL]) !== ficheVue) M.ficheAJour(); }
    if (ouverte()) M.sansPerdre(document.getElementById("page"), rendre); return; }
  /* Merly d'avant la 0.9.8 */
  const o = LISTE[SEL]; filtrerVue(); const i = LISTE.indexOf(o); SEL = i >= 0 ? i : Math.max(0, Math.min(SEL, LISTE.length - 1));
  if ($(".cols").classList.contains("en-page")) compteurs(); else tout(); if (ouverte()) rendre(); }

/* ---------- la page ---------- */
const asp = k => J.e.regl.asp.find(a => a.k === k);
const nb = v => Number(v).toLocaleString("fr-FR");
const vide = v => v == null || v === "";
const bt = (a, x, t, c, plus) => `<button class="bt ${c || ""}" data-a="${a}" data-x="${esc(x)}" ${plus || ""}>${t}</button>`;
const lien = (a, x, t) => `<span class="ju-lien" data-a="${a}" data-x="${esc(x)}">${t}</span>`;
const seg = L => `<div class="so-seg">${L.map(([a, x, t, on, c]) => `<button class="${on ? "on " + (c || "") : ""}" data-a="${a}" data-x="${esc(x)}">${t}</button>`).join("")}</div>`;
const cub = n => n == null ? `<div class="cube-vide" title="Pas assez d'infos dans l'annonce pour une note">?</div>` : `<div class="hex">${cube(n).replace(/^<div class="hex[^"]*"[^>]*>|<\/div>$/g, "")}</div>`;
const parId = id => TOUT.find(o => o.id === id);

function rendre() {
  const p = document.getElementById("page"); if (!p) return; p.classList.add("so-plein");
  if (J.err) { p.innerHTML = `<div class="vide">Le Juge n'a pas pu démarrer : ${esc(J.err)}</div>`; return; }
  if (!J.e) { p.innerHTML = `<div class="vide"><span class="ju-roue"></span> Le Juge ouvre ses dossiers…</div>`; return; }
  const E = J.e, nv = aTrier().length, tri = E.tri, pret = E.retours >= E.besoin, haut = $(".so-d") ? $(".so-d").scrollTop : 0, memo = p.dataset.juVue === J.vue;
  const it = (k, nm, sous, b) => `<button class="so-it ${J.vue === k ? "on" : ""}" data-a="vue" data-x="${k}">${b ? `<span class="ju-badge">${b}</span>` : ""}<span class="nm">${nm}</span><span class="k">${sous}</span></button>`;
  const ec = vraies().filter(ecartee).length;
  p.innerHTML = `<div class="so-tete"><div><h2>Juge</h2><div class="sous">Il trie tes offres et les note selon ce qui compte pour toi.</div></div>
  <div class="act">${J.enc ? `<div class="k">Tri en cours</div>` : nv ? `<div class="k">${pl(nv, "nouvelle")} offre${nv > 1 ? "s" : ""}<br>pas encore triée${nv > 1 ? "s" : ""}</div>${bt("trier", "", "Lancer le tri", "noir gros")}` : `<div class="k">${vraies().length ? "Toutes tes offres<br>sont triées" : "Pas encore d'offre<br>à trier"}</div>`}</div></div>
 <div class="so-corps"><div class="so-g so-rnav ju-nav">
  ${it("asp", "Ce qui compte pour toi", "5 aspects", !(asp("rap").metiers || []).length && !(E.rech || []).length ? "!" : "")}
  ${it("cond", "Tes conditions", pl(fermes().length, "obligatoire"))}
  ${it("compris", "Ce que j'ai appris de toi", J.compris ? (J.compris.length ? pl(J.compris.length, "remarque") : "Rien encore") : "D'après tes choix")}
  <div class="so-gt"></div>
  ${it("tri", "Tri des offres", nv ? `${nb(nv)} à trier` : tri ? pl(ec, "écartée") : "Rien à trier", nv || "")}
  ${it("prog", E.proposee ? "Nouvelle version prête" : J.calc ? "Calcul en cours" : pret ? "Nouvelle version possible" : "Progrès", E.proposee ? "À regarder" : pret ? "Lance le calcul quand tu veux" : `${E.retours} retour${E.retours > 1 ? "s" : ""} sur ${E.besoin}`, E.proposee || pret ? "1" : "")}
  ${it("hist", "Historique", `Version ${E.active} en place`)}
  ${it("ent", "Tes entreprises", `${pl(E.regl.fav.length, "favorite")}, ${E.regl.noir.length} en liste noire`)}
  ${it("envoi", "Envoyer un retour", "sur le Juge, à l'équipe dev")}
 </div><div class="so-d"><div class="so-d-in">${({ tri: vTri, prog: vProg, compris: vApp, cond: vCond, hist: vHist, asp: vAsp, ent: vEnt, envoi: vEnvoi })[J.vue]()}</div></div></div>`;
  p.dataset.juVue = J.vue; if (memo) $(".so-d").scrollTop = haut;
}

/* ----- Tri ----- */
function vTri() {
  const E = J.e, nv = aTrier().length, sansM = !(asp("rap").metiers || []).length && !(E.rech || []).length;
  const regles = `<div class="so-sec"><h4>Ce qui écarte une offre<span>tes conditions obligatoires</span></h4><div class="so-boite"><div class="ju-chips">${fermes().map(k => `<span class="ju-chip moins">${CONDS[k]} : ${esc(condTxt(k)) || "à remplir"}</span>`).join("")}<span class="ju-chip moins">Liste noire : ${pl(E.regl.noir.length, "entreprise")}</span></div>
  <div class="k" style="margin-top:10px">Le reste n'écarte jamais : ça fait juste monter ou baisser la note. Une info absente de l'annonce n'écarte jamais non plus. ${lien("vue", "cond", "Changer")}</div></div></div>`;
  const avert = sansM ? `<div class="ju-note">Le Juge ne connaît pas encore tes métiers : ses notes seront peu utiles. ${lien("vue", "asp", "Les ajouter")}</div>` : "";
  if (J.enc) return `<h3 class="so-h3"><span class="ju-roue"></span> Tri en cours</h3><div class="k" style="font-size:14px"><b id="ju-tn" style="color:var(--ink)">${J.enc.fait}</b> offres lues sur ${J.enc.total}. Tu peux continuer à utiliser Merly.</div>${regles}`;
  if (!vraies().length) return `<h3 class="so-h3">Pas encore d'offre à trier</h3><div class="k" style="font-size:14px">Ajoute des offres à Merly, puis reviens ici. En attendant, dis au Juge ce qui compte pour toi.</div><div style="margin-top:20px">${bt("vue", "asp", "Ce qui compte pour toi", "noir gros")}</div>${regles}`;
  if (nv) return `<h3 class="so-h3">${pl(nv, "nouvelle")} offre${nv > 1 ? "s" : ""} à trier</h3><div class="k" style="font-size:14px">Le Juge écarte celles qui ne respectent pas une condition obligatoire, et note les autres. Rien n'est supprimé : tu pourras tout revoir.</div>${avert}
  <div style="margin-top:20px">${bt("trier", "", "Lancer le tri", "noir gros")}</div>${regles}${E.tri ? resultat() : ""}`;
  return `<h3 class="so-h3">${E.tri ? `Tri du ${jour(E.tri.quand) === "aujourd'hui" ? "jour" : jour(E.tri.quand)} : ${pl(E.tri.lues, "offre")} lue${E.tri.lues > 1 ? "s" : ""}` : "Rien à trier"}</h3><div class="k" style="font-size:14px">Si une offre écartée t'intéresse, remets-la : le Juge ne l'écartera plus.</div>${avert}${resultat()}${regles}`;
}
function resultat() {
  const T = vraies().filter(o => !traitee(o) && !expiree(o) && triee(o)), E = T.filter(ecartee), G = T.filter(o => !ecartee(o)).sort((a, b) => (b.n ?? -1) - (a.n ?? -1)), vu = J.triVu; let l;
  if (vu === "gardees") l = `<div class="so-boite">${G.slice(0, 8).map(o => `<div class="ju-row clic" data-a="voir" data-x="${esc(o.id)}">${cub(o.n)}<div class="t">${txt(o.t)}</div><div class="dr"><span class="k">${txt(o.c)}</span></div><div class="k">${txt(o.e)} · ${txt(o.v)}</div></div>`).join("") || `<div class="k">Aucune offre gardée pour l'instant.</div>`}
   ${G.length ? `<div class="k" style="padding-top:10px;border-top:1px solid var(--line)">${G.length > 8 ? `Et ${nb(G.length - 8)} autre${G.length > 9 ? "s" : ""}, rangée${G.length > 9 ? "s" : ""}` : "Rangées"} dans « À voir » de la meilleure note à la moins bonne. ${lien("avoir", "", "Ouvrir À voir")}</div>` : ""}</div>`;
  else { const g = new Map(); E.forEach(o => { const [r, a] = J.v[o.id].ec; if (!g.has(r)) g.set(r, { a, l: [] }); g.get(r).l.push(o); });
    l = [...g.entries()].sort((a, b) => b[1].l.length - a[1].l.length).map(([r, x], i) => { const ouv = J.triOuv === r || (J.triOuv === null && i === 0);
      return `<div class="so-boite"><div class="so-li" style="cursor:pointer" data-a="raison" data-x="${esc(ouv ? "" : r)}"><div><b>${esc(r)}</b> <span class="k">· ${pl(x.l.length, "offre")}</span><div class="k">Règle : ${esc(x.a)}</div></div><span class="ju-lien">${ouv ? "Masquer" : "Voir"}</span></div>
   ${ouv ? `<div style="margin-top:8px">${x.l.slice(0, J.max).map(o => `<div class="ju-row clic" data-a="voir" data-x="${esc(o.id)}">${cub(o.n)}<div class="t">${txt(o.t)}</div><div class="dr">${btRemettre(o.id)}</div><div class="k">${txt(o.e)}${J.v[o.id].ec[2] ? ` · l'annonce dit <span class="ju-cit">« ${txt(J.v[o.id].ec[2])} »</span>` : ""}</div></div>`).join("")}${x.l.length > J.max ? `<div class="k" style="padding-top:8px">Et ${nb(x.l.length - J.max)} autres du même genre. ${lien("plus", "", "En voir plus")}</div>` : ""}</div>` : ""}</div>`; }).join("") || `<div class="so-boite"><div class="k">Aucune offre écartée.</div></div>`; }
  return `<div class="ju-chif" style="margin-top:18px"><div class="${vu === "gardees" ? "on" : ""}" data-a="trivu" data-x="gardees"><b>${nb(G.length)}</b><span class="k">gardée${G.length > 1 ? "s" : ""} dans « À voir »</span></div>
   <div class="${vu === "ecartees" ? "on" : ""}" data-a="trivu" data-x="ecartees"><b>${nb(E.length)}</b><span class="k">écartée${E.length > 1 ? "s" : ""}, chacune avec sa raison</span></div></div>
  <div class="so-sec"><h4>${vu === "gardees" ? "Les mieux notées" : "Pourquoi elles sont écartées"}<span>${vu === "gardees" ? "clique une offre pour l'aperçu" : "clique une raison, puis une offre"}</span></h4>${l}</div>`;
}
/* ---------- les cinq aspects d'une offre : une ligne chacun, à déplier pour voir les phrases de l'annonce ---------- */
function aspects(v) { const P = J.e.poids, ok = v.cond || [];
  return `<div class="jv-as">${ok.length ? `<div class="jv-cond">Conditions obligatoires : ${ok.map(([k, e]) => `<span title="${e === "ok" ? "L'annonce le confirme" : "L'annonce n'en parle pas"}"><b>${e === "ok" ? "✓" : "?"} ${CONDS[k]}</b> ${esc(condTxt(k))}</span>`).join("")}</div>` : ""}
 ${Object.entries(NOMS).map(([k, nom]) => { const [n, w, S] = v.a[k] || [null, "", []], ou = !!J.ouv[k];
    return `<div class="jv-a"><div class="crit ${n == null ? "inconnu" : n >= 75 ? "haut" : n >= 50 ? "moyen" : "bas"}" role="button" tabindex="0" aria-expanded="${ou}" data-a="deplier" data-x="${k}" title="${ou ? "Replier" : "Voir le détail"}"><div class="n">${nom}</div>${distrib(k, n == null ? -1 : n)}<div class="p ${n == null ? "jv-cr" : ""}">${n == null ? "à creuser" : n} <span class="fl">${ou ? "▴" : "▾"}</span></div><div class="why">${esc(w)}${P[k] ? "" : " Ne compte pas dans ta note."}</div></div>
  <div class="jv-d" ${ou ? "" : "hidden"}>${S.map(([s, t, q]) => `<div class="jv-s ${s === "p" ? "p" : s === "m" ? "m" : ""}"><i>${s === "p" ? "+" : s === "m" ? "−" : "?"}</i><div>${esc(t)}${q ? ` <q>${txt(q)}</q>` : ""}</div></div>`).join("") || `<div class="k">Rien de plus dans l'annonce.</div>`}</div></div>`; }).join("")}
 <div class="jv-imp">Ce qui pèse le plus pour toi : ${Object.keys(NOMS).filter(k => P[k] > 1).sort((a, b) => P[b] - P[a]).map(k => NOMS[k]).join(", ") || "rien de précis"}. ${lien("changer", "", "Changer")}</div></div>`; }
const titreNote = n => n == null ? "Pas de note générale" : `Pourquoi ${n} ?`;
/* ouvre ou replie une ligne sur place : la fiche ne bouge pas, et ce qu'on écrit reste */
function deplier(k, el) { const ou = J.ouv[k] = !J.ouv[k]; el.setAttribute("aria-expanded", ou); el.title = ou ? "Replier" : "Voir le détail"; el.querySelector(".fl").textContent = ou ? "▴" : "▾"; el.nextElementSibling.hidden = !ou; }

/* ---------- tri : à la main, ou tout seul quand des offres arrivent. Même fenêtre d'avancement, Merly reste utilisable ---------- */
let tF, tD = 0; /* tD : début du tri. En moins d'une seconde, pas de fenêtre */
function avance(fait, total, fini) { let d = $(".jv-tri"); if (!d) { if (fini || Date.now() - tD < 1000) return; clearTimeout(tF); d = document.body.appendChild(Object.assign(document.createElement("div"), { className: "jv-tri" })); d.setAttribute("role", "status"); d.innerHTML = `<h3>Le Juge trie tes offres</h3><div class="k">Tu peux continuer à utiliser Merly.</div><div class="b"><i></i></div><div class="k" id="ju-av"></div>`; }
  d.querySelector(".b i").style.width = (total ? fait / total * 100 : 0) + "%"; d.querySelector("#ju-av").textContent = fini || `${pl(fait, "offre")} lue${fait > 1 ? "s" : ""} sur ${nb(total)}`;
  clearTimeout(tF); if (fini) tF = setTimeout(() => d.remove(), 2500); }
async function chercherRech() { /* les recherches de Scrapping, s'il est là : elles s'ajoutent aux métiers tapés */
  if (!MODULES.scrapping) return; const L = await M.lire("scrapping", "rech"), T = (Array.isArray(L) ? L : []).filter(r => r && !r.retire && r.t).map(r => String(r.t));
  if (JSON.stringify(T) !== JSON.stringify(J.e.rech) && await appel("recherches", T)) { J.e.rech = [...new Set(T)]; return true; } }
async function trier() {
  if (J.enc || !J.e) return; const L = aTrier(); if (!L.length) return;
  J.enc = { fait: 0, total: L.length }; tD = Date.now(); const vieux = $(".jv-tri"); if (vieux) { clearTimeout(tF); vieux.remove(); } setTimeout(() => { if (J.enc) avance(J.enc.fait, J.enc.total); }, 1020); if (ouverte()) M.sansPerdre ? M.sansPerdre(document.getElementById("page"), rendre) : rendre();
  try {
    await chercherRech();
    const pas = Math.max(20, Math.ceil(L.length / 20));
    for (let i = 0; i < L.length; i += pas) { const b = L.slice(i, i + pas).map(o => o.id); await appel("lire", b); J.enc.fait = Math.min(L.length, i + pas); avance(J.enc.fait, L.length); const e = document.getElementById("ju-tn"); if (e) e.textContent = J.enc.fait; }
    await noter(); /* toutes, pas seulement les nouvelles : chaque offre qui arrive précise les mots du métier, donc les notes des autres */
    const la = new Set(TOUT.map(o => o.id)), vus = {}; Object.keys((J.e.tri && J.e.tri.vus) || {}).forEach(i => { if (la.has(i)) vus[i] = 1; }); L.forEach(o => vus[o.id] = 1);
    const t = { quand: Date.now(), lues: L.length, vus }; await ecrire("tri", t); J.e.tri = t; J.triVu = "gardees"; J.triOuv = null; J.autoKo = false;
    const g = L.filter(o => !ecartee(o)).length, e = L.length - g; avance(1, 1, `Fini : ${pl(g, "gardée")}, ${pl(e, "écartée")}${e ? (e > 1 ? " avec leur raison" : " avec sa raison") : ""}`);
  } catch (e) { J.autoKo = true; const d = $(".jv-tri"); if (d) d.remove(); rate(e); } finally { J.enc = null; afficher(); }
}
/* tout seul : dès que des offres pas encore triées sont là, une fois la collecte finie, et si le Juge connaît au moins un métier */
let tA;
const connait = () => !!(asp("rap").metiers || []).length || !!(J.e.rech || []).length || MODULES.scrapping;
function auto() { if (!J.auto || J.autoKo || J.enc || !J.e || J.err || tA || !aTrier().length || !connait()) return;
  tA = setTimeout(async () => { tA = null; if (!MODULES.juge || !J.auto) return; const e = document.getElementById("etat"); if (e && e.classList.contains("actif")) return auto();
    try { await chercherRech(); if ((asp("rap").metiers || []).length || (J.e.rech || []).length) await trier(); } catch (x) { J.autoKo = true; console.error(x); } }, 1500); }
/* Une offre en liste noire ne se remet pas seule : c'est l'entreprise qu'on retire de la liste. */
const btRemettre = (id, c) => J.v[id].ec[1] === "liste noire" ? bt("sortirNoir", id, "Retirer de la liste noire", c) : bt("remettre", id, "La remettre", c);
async function sortirNoir(id) { const o = parId(id), R = J.e.regl; if (!o) return; try { R.noir = R.noir.filter(x => !meme(x, o.e)); await ecrire("regl", R); await noter(); afficher(); const ec = J.v[id] && J.v[id].ec; toast(ec ? `Retirée de la liste noire. L'offre reste écartée : ${ec[0]}` : `${o.e} : retirée de la liste noire`); } catch (e) { rate(e); } }
async function remettre(id) { try { await appel("remettre", id); J.e.remis[id] = 1; await noter([id]); afficher(); toast("Remise dans « À voir »"); } catch (e) { rate(e); } }
function voir(id) { const o = parId(id), v = J.v[id]; if (!o || !v) return; const ec = ecartee(o) ? v.ec : null, xp = expiree(o), d = document.createElement("div"); d.className = "ju-mod so-plein"; const t = String(o.texte || "");
  d.innerHTML = `<div><span class="x" data-a="fermer">×</span><div class="f-hd">${cub(v.n)}<div>${ec ? `<div class="chips"><span class="chip" style="background:#fbe9e7">Écartée par le tri</span></div>` : xp || v.verif || peu(v) ? `<div class="chips">${xp ? `<span class="chip">Expirée</span>` : ""}${puces(v)}</div>` : ""}<div class="titre" style="font-size:26px">${txt(o.t)}</div><div class="qui">${txt(o.e)} · ${txt(o.v)}</div></div></div>
  ${ec ? `<div class="ju-aide" style="margin-top:14px">${esc(ec[0])}${ec[2] ? ` : l'annonce dit <span class="ju-cit">« ${txt(ec[2])} »</span>` : ""}</div>` : ""}
  <div class="bloc"><h4>${titreNote(v.n)}</h4>${aspects(v)}</div>
  <div class="bloc"><h4>L'annonce</h4><div class="ju-desc">${t ? txt(t.slice(0, 6000)) + (t.length > 6000 ? "…" : "") : "Le texte de l'annonce n'a pas été récupéré."}</div></div>
  <div style="display:flex;gap:8px;margin-top:16px">${ec ? btRemettre(id, "noir") : xp ? bt("revivre", id, "La remettre", "noir") : ""}${bt("fermer", "", "Fermer")}</div></div>`;
  document.body.appendChild(d); }

/* ---------- sous la liste : les offres à vérifier, puis les expirées, repliées ---------- */
const peu = v => !!(v && v.peu && v.n != null);
const puces = v => v.verif ? `<span class="chip">Le Juge n'a pas compris ce métier</span>` : peu(v) ? `<span class="chip ju-peu" title="Le Juge n'a pu noter que ${pl(v.connus, "aspect")} sur 5 : cette note est moins sûre">Peu d'infos</span>` : "";
const ligneDe = r => LISTE[+(r.getAttribute("onclick").match(/\d+/) || [-1])[0]];
const titreGr = (k, nom, n, sous) => `<button class="ju-gr" data-a="grp" data-x="${k}" aria-expanded="${!!J.grp[k]}"><b>${nom}</b><span class="ju-badge">${n}</span><span class="fl">${J.grp[k] ? "▴" : "▾"}</span><span class="k">${sous}</span></button>`;
const etapeVue = o => o.statut !== "non" && !o.fin && (VUE === "voir" ? !(o.et > 0) : VUE === "int" && o.et === 1);
function grouper() { const z = document.getElementById("lignes"); if (!z) return; z.querySelectorAll(".ju-gr,.ju-xl").forEach(e => e.remove()); if (!J.e) return;
  const L = [...z.querySelectorAll(".l")].map(r => [r, ligneDe(r)]).filter(([, o]) => o && !o.exemple), V = VUE === "voir" ? L.filter(([, o]) => aVerif(o)) : [];
  L.forEach(([r, o]) => { const m = r.querySelector(".m"); r.classList.remove("ju-plie"); if (m && peu(triee(o) || traitee(o) ? J.v[o.id] : null) && !m.querySelector(".ju-peu")) m.insertAdjacentHTML("afterbegin", `<span class="ju-peu">Peu d'infos</span>`); });
  if (V.length) { V[0][0].insertAdjacentHTML("beforebegin", titreGr("verif", "À vérifier", V.length, V.length > 1 ? "Le Juge n'a pas compris ces métiers" : "Le Juge n'a pas compris ce métier"));
    V.forEach(([r]) => { r.classList.toggle("ju-plie", !J.grp.verif); const c = r.querySelector(".cube-vide"); if (c) c.title = "Le Juge n'a pas compris ce métier"; }); }
  const X = TOUT.filter(o => expiree(o) && etapeVue(o) && passe(o)).sort((a, b) => J.e.exp[b.id] - J.e.exp[a.id]);
  if (X.length) z.insertAdjacentHTML("beforeend", titreGr("exp", "Expirées", X.length, X.length > 1 ? "Ces annonces ne sont plus en ligne" : "Cette annonce n'est plus en ligne") +
    (J.grp.exp ? X.map(o => `<div class="ju-xl" data-a="voir" data-x="${esc(o.id)}"><div class="t">${txt(o.t)}</div>${bt("revivre", o.id, "La remettre", "rt-bt")}<div class="k">${txt(o.e)}</div></div>`).join("") : "")); }
async function noterExp(id, oui) { const o = parId(id); if (!o) return; const X = Object.assign({}, J.e.exp); if (oui) X[id] = Date.now(); else delete X[id];
  try { await ecrire("exp", X); J.e.exp = X; } catch (e) { rate(e); return; }
  if (oui) { apresEtape(o); toast("Rangée dans « Expirées », en bas de la liste"); } else { afficher(); toast(o.et > 0 ? "Remise dans « Intéressé »" : "Remise dans « À voir »"); } }

/* ---------- « Ajouter ce métier ? », après « Intéressé » sur une offre à vérifier ---------- */
const fermerQ = () => document.querySelectorAll(".jv-q").forEach(e => e.remove());
async function demander(o) { const t = await appel("metier_propose", o.id); if (!t || choix(o) !== true) return; fermerQ();
  const d = document.body.appendChild(Object.assign(document.createElement("div"), { className: "jv-q so-plein" })); d.setAttribute("role", "dialog"); d.setAttribute("aria-label", "Ajouter ce métier ?"); d.dataset.o = o.id;
  d.innerHTML = `<button class="x" data-a="qPlus" title="Plus tard" aria-label="Plus tard">×</button><h3>Ajouter ce métier ?</h3><div class="k">Cette offre t'intéresse, mais le Juge ne connaît pas ce métier. Ajoute-le : il notera aussi les offres de ce genre.</div>
  <input id="ju-q" maxlength="60" aria-label="Le métier" value="${esc(t)}"><div class="bas">${bt("qNon", "", "Non")}${bt("qOui", "", "Ajouter", "noir")}</div>`; }
function ajouterQ() { const v = $("#ju-q").value.trim().replace(/\s+/g, " "), a = asp("rap"); if (!v) return toast("Écris le nom du métier"); a.metiers = a.metiers || [];
  if (!a.metiers.some(m => m.toLowerCase() === v.toLowerCase())) a.metiers.push(v); fermerQ(); reglage(ouverte()); toast(`« ${v} » ajouté à tes métiers. Tu peux le retirer dans la page Juge.`); }

/* ----- Progrès, nouvelle version ----- */
function compare(n) { const L = J.apL; if (!L) return `<div class="so-boite"><span class="ju-roue"></span></div>`; if (!L.offres.length) return `<div class="so-boite"><div class="k">${L.n ? "Aucune de tes offres à voir ne change de place." : "Tu n'as pas d'offre à voir en ce moment : rien à comparer."}</div></div>`;
  const pla = (n, r) => n == null ? "à vérifier" : nb(r);
  return `<div class="k" style="margin-bottom:10px;font-size:13.5px">${L.bouge > 1 ? `${nb(L.bouge)} offres à voir sur ${nb(L.n)} changent` : `1 offre à voir sur ${nb(L.n)} change`} de place.${L.bouge > L.offres.length ? " Voici celles qui bougent le plus." : ""}</div>
 <div class="so-boite">${L.offres.map(x => { const o = parId(x.id); return o ? `<div class="ju-row deux clic" data-a="voir" data-x="${esc(x.id)}">${cub(x.a)}<span class="fl">→</span>${cub(x.b)}<div class="t">${txt(o.t)}</div><div class="dr"><span class="ju-dec ${x.rb < x.ra ? "oui" : "non"}" title="Sa place dans « À voir », avant et après">${x.rb < x.ra ? "▲" : "▼"} ${x.a == null ? "" : "place "}${pla(x.a, x.ra)} → ${pla(x.b, x.rb)}</span></div><div class="k">${txt(o.e)}</div></div>` : ""; }).join("")}</div>`; }
async function chargerApercu(n) { J.apL = null; rendre(); try { J.apL = await appel("apercu", n); } catch (e) { J.apL = { n: 0, bouge: 0, offres: [] }; rate(e); } if (ouverte()) rendre(); }
function vProg() {
  const E = J.e, v = E.versions.find(x => x.n === E.active) || E.versions[0], suiv = Math.max(...E.versions.map(x => x.n)) + 1;
  if (E.proposee) return vIter();
  if (J.calc) return `<h3 class="so-h3"><span class="ju-roue"></span> Le Juge prépare la version ${suiv}</h3><div class="k" style="font-size:14px">Il relit tes ${E.total} retours et cherche ce qui revient dans tes oui, tes non et tes « pourquoi ».</div>`;
  const place = `<div class="so-sec"><h4>Version en place</h4><div class="so-boite"><div class="so-li"><div><b>Version ${v.n}</b> <span class="k">· depuis ${jour(v.quand) === "aujourd'hui" ? "aujourd'hui" : "le " + jour(v.quand)}</span><div class="k">${esc(v.e)}</div></div>${bt("vue", "hist", "Historique")}</div></div></div>`;
  if (E.retours >= E.besoin) return `<h3 class="so-h3">Tu as ${E.retours} retours : de quoi faire une nouvelle version</h3><div class="k" style="font-size:14px">Le Juge relit tout ce que tu lui as dit, prépare une nouvelle version, puis te montre ce qu'elle changerait. Rien ne change tant que tu n'as pas dit oui.</div>
  <div style="margin-top:20px;display:flex;gap:12px;align-items:center">${bt("calculer", "", `Lancer le calcul de la version ${suiv}`, "noir gros")}<span class="k">Tu peux aussi attendre d'avoir plus de retours.</span></div>${place}`;
  return `<h3 class="so-h3">Ton Juge apprend de tes retours</h3><div class="k" style="font-size:14px">Un retour, c'est un oui ou un non sur une offre, avec ou sans « pourquoi ». Quand il en a assez, le Juge te propose une nouvelle version de ses notes : 10 retours pour la 2<sup>e</sup> version, 10 ensuite, puis 20 à chaque fois. Il ne la propose que si elle devine nettement mieux.</div>
 <div class="so-sec"><h4>Prochaine version<span>${E.retours} / ${E.besoin}</span></h4><div class="so-boite"><div class="ju-pts">${Array.from({ length: E.besoin }, (_, i) => `<i class="${i < E.retours ? "on" : ""}"></i>`).join("")}</div>
  <div class="k" style="margin-top:8px">Encore ${pl(E.besoin - E.retours, "retour")}. Il lui faut des oui et des non. Les « pourquoi » l'aident aussi, même en vrac.</div></div></div>${place}`; }
function vIter() { const E = J.e, P = E.proposee;
  return `<h3 class="so-h3">La version ${P.n} est prête <span class="ju-badge">${P.r} retours</span></h3><div class="k" style="font-size:14px">Regarde ce qui change et les offres qui changent de place, puis applique, ou attends.</div>
 <div class="so-sec"><h4>Ce qui change<span>réponds seulement si tu sais</span></h4><div class="k" style="margin-bottom:8px;font-size:13.5px">« Non » retire ce changement de la nouvelle version. Si tu ne sais pas, laisse vide. Reclique sur un bouton pour l'enlever.</div><div class="so-boite">${P.change.map(c => { const v = E.avisC[c.id], co = J.com[c.id] !== undefined ? J.com[c.id] : E.com[c.id];
    return `<div class="so-li" style="display:block"><div style="display:flex;gap:12px;align-items:flex-start"><span class="ju-chip ${c.s === "+" ? "plus" : c.s === "-" ? "moins" : ""}">${c.s === "-" ? "−" : esc(c.s)}</span><div style="flex:1"><b>${esc(c.t)}</b><div class="k">${esc(c.d)}</div></div>${seg([["avisC", c.id + "|1", "Oui, c'est bien", v === 1], ["avisC", c.id + "|0", "Non", v === 0]])}${co === undefined ? lien("com", c.id, "Commenter") : ""}</div>
   ${co !== undefined ? `<div class="ju-com"><input data-com="${esc(c.id)}" maxlength="300" placeholder="Ton commentaire" value="${esc(co)}">${bt("comOk", c.id, "OK")}</div>` : ""}</div>`; }).join("")}</div></div>
 <div class="so-sec"><h4>Tes offres qui changent de place<span>note avant, note après</span></h4>${compare(P.n)}</div>
 <div class="so-sec" style="display:flex;gap:10px;align-items:center;flex-wrap:wrap">${bt("appliquer", "", `Appliquer la version ${P.n}`, "noir gros")}${bt("attendre", "", "Pas maintenant", "gros")}
  <span class="k" style="flex:1;min-width:240px">Si tu attends, la version ${E.active} reste en place et le Juge recalculera avec plus de retours.</span></div>`; }
async function calculer() { if (J.calc) return; J.calc = true; rendre(); let r;
  try { r = await appel("calculer"); await recharger(); } catch (e) { rate(e); } J.calc = false;
  if (r && r.rien) { toast("Rien de net dans tes retours : la version en place reste la bonne"); rendre(); } else if (J.e.proposee) await chargerApercu(J.e.proposee.n); else rendre(); }
async function decider(f, msg, ...a) { try { await appel(f, ...a); await recharger(); J.ap = J.apL = J.compris = null; J.com = {}; await noter(); afficher(); toast(msg); } catch (e) { rate(e); } }

/* ----- Historique ----- */
function vHist() { const E = J.e, ap = J.ap;
  return `<h3 class="so-h3">Historique</h3><div class="k" style="font-size:14px">Chaque version est gardée avec sa date. Avant de revenir à une ancienne, regarde ce que ça changerait sur tes offres.</div>
 <div class="so-sec"><h4>Tes versions</h4><div class="so-boite">${E.versions.slice().reverse().map(v => `<div class="so-li"><div><b>Version ${v.n}</b> <span class="k">· ${jour(v.quand)} · ${v.r ? `calculée sur ${pl(v.r, "retour")}` : "avant tout retour"}</span><div class="k">${esc(v.e)}</div></div>${v.n === E.active ? `<span class="ju-badge">En place</span>` : bt("apercu", ap === v.n ? "" : v.n, ap === v.n ? "Fermer l'aperçu" : "Aperçu", ap === v.n ? "noir" : "")}</div>`).join("")}</div></div>
 ${ap ? `<div class="so-sec"><h4>Avec la version ${ap}<span>tes offres qui changent de place</span></h4>${compare(ap)}<div style="display:flex;gap:10px;margin-top:14px">${bt("revenir", ap, `Revenir à la version ${ap}`, "noir gros")}${bt("apercu", "", `Garder la version ${E.active}`, "gros")}</div></div>` : ""}`; }

/* ----- Ce qui compte pour toi : cinq aspects ----- */
const chip = (a, x, t, on, plus) => `<span class="ju-chip ${on ? "plus" : ""}" style="cursor:pointer" data-a="${a}" data-x="${esc(x)}" ${plus || ""}>${t}</span>`;
const pil = (a, x, t, on) => `<button class="${on ? "on" : ""}" aria-pressed="${on ? "true" : "false"}" data-a="${a}" data-x="${esc(x)}">${t}</button>`;
const inp = (cle, v, taille, nom, plus) => `<input id="ju-v-${esc(cle.replace(/\|/g, "-"))}" data-val="${esc(cle)}" size="${taille}" aria-label="${esc(nom)}" value="${vide(v) ? "" : esc(plus || isNaN(v) ? v : nb(v))}" ${plus || 'inputmode="numeric"'}>`;
function envies(env) { const q = J.envQ.toLowerCase(), plein = env.length >= ENV_MAX;
  const vues = [...env, ...ENV_COURT.filter(x => !env.includes(x))];
  return `<div class="jv-pl">${vues.map(x => pil("env", x, esc(x), env.includes(x))).join("")}<span class="ju-lien" data-a="envTout" data-x="">${J.envTout ? "Moins d'envies" : "Toutes les envies"}</span><span class="ju-badge" style="${plein ? "background:#f3c5bf" : ""}">${env.length} / ${ENV_MAX}</span></div>
  ${J.envTout ? `<div class="ju-envs jv-l"><input class="ju-in" id="ju-envq" placeholder="Chercher une envie : autonomie, dehors, équipe…" value="${esc(J.envQ)}">
  ${Object.entries(ENV_CAT).map(([cat, l]) => { const v = l.filter(c => !q || c.toLowerCase().includes(q) || cat.toLowerCase().includes(q)); if (!v.length) return ""; const ouv = q || J.envCat === cat, n = l.filter(c => env.includes(c)).length;
    return `<div class="ju-ecat"><div class="h" data-a="envCat" data-x="${esc(cat)}"><b>${esc(cat)}</b> <span class="k">${n ? pl(n, "choisie") + " · " : ""}${l.length} envies</span><span class="k" style="margin-left:auto">${ouv ? "▴" : "▾"}</span></div>${ouv ? `<div class="ju-chips" style="padding:8px 0 4px">${v.map(c => chip("env", c, (env.includes(c) ? "✓ " : "+ ") + esc(c), env.includes(c))).join("")}</div>` : ""}</div>`; }).join("")}</div>` : ""}`; }
function detAsp(a) {
  if (a.k === "rap") { const L = a.metiers || [], R = (J.e.rech || []).filter(r => !L.some(m => m.toLowerCase() === r.toLowerCase()));
    return `<div class="jv-f"><span>Tes métiers</span>${L.map((m, i) => `<span class="ju-chip plus">${esc(m)} <a role="button" aria-label="Retirer ${esc(m)}" data-a="metMoins" data-x="${i}">×</a></span>`).join("")}${R.map(r => `<span class="ju-chip" title="Vient de tes recherches dans Scrapping">${esc(r)}</span>`).join("")}
   <input id="ju-met" size="26" maxlength="60" aria-label="Ajouter un métier" placeholder="Un métier, comme « vendeur »">${bt("metPlus", "", "Ajouter")}</div>`; }
  if (a.k === "sal") return `<div class="jv-f">Je vise ${inp("sal|vise", a.vise, 6, "Salaire visé")} € net par mois${vide(a.haut) ? "" : `, et jusqu'à ${inp("sal|haut", a.haut, 6, "Haut de ta fourchette")} €`}</div>`;
  if (a.k === "per") return `<div class="jv-f">Je pars de <input id="ju-ville" size="18" maxlength="80" aria-label="Ta commune" placeholder="Ta commune" value="${esc(a.ville || "")}">${vide(a.kmin) ? "" : `, au moins ${inp("per|kmin", a.kmin, 3, "Distance au moins")} km,`} ${inp("per|km", a.km, 3, "Distance au plus")} km au plus <span class="k">${!a.ville ? "Reste sur ton ordinateur" : !a.dist ? `La distance ne compte pas. ${lien("dist", "1", "La compter")}` : J.ville === null ? "" : J.ville ? `✓ ${esc(J.ville.nom)} (${esc(J.ville.dep)})` : "Commune pas reconnue : vérifie l'écriture"}</span></div>${envies(a.env || [])}`;
  return ""; }
function vAsp() {
  return `<h3 class="so-h3">Ce qui compte pour toi</h3><div class="k" style="font-size:14px">Cinq notes de 0 à 100. Tu choisis combien chacune pèse.</div>
 <div class="so-sec"><h4>Tes cinq aspects<span>importance</span></h4><div class="so-boite">${J.e.regl.asp.map(a => { const vrai = J.e.poids[a.k];
    return `<div class="so-li" style="display:block"><div class="jv-g"><div><b style="font-weight:500">${NOMS[a.k]}</b><div class="k">${DESC[a.k]}</div></div>${seg(NIV.map((t, i) => ["poids", a.k + "|" + i, t, a.p === i]))}
  ${vrai !== a.p ? `<div class="k jv-l">Avec ce que tu as accepté dans la version ${J.e.active} : ${NIV[vrai].toLowerCase()}.</div>` : ""}${detAsp(a)}</div></div>`; }).join("")}</div></div>`; }

/* ----- Tes conditions ----- */
const jj = d => d.split("-").reverse().join("/");
function condTxt(k) { const c = J.e.regl.cond[k], ou = L => L.join(" ou ");
  if (k === "langue") return ou((c.ch || []).map(x => LANGUES[x] || x));
  if (c.ch) return k === "contrat" ? ou(c.ch) : c.ch.join(", ");
  if (k === "exp") return vide(c.max) ? vide(c.min) ? "" : `au moins ${nb(c.min)} ans` : vide(c.min) ? `${nb(c.max)} ans au plus` : `de ${nb(c.min)} à ${nb(c.max)} ans`;
  if (k === "dates") return [c.debut && `début après le ${jj(c.debut)}`, c.fin && `début avant le ${jj(c.fin)}`, vide(c.dmin) ? "" : `au moins ${nb(c.dmin)} mois`, vide(c.dmax) ? "" : `${nb(c.dmax)} mois au plus`].filter(Boolean).join(", ");
  if (k === "metier") return "les tiens, et ceux qui s'en approchent"; if (k === "horaires") return "ni week-end, ni nuit, ni décalés";
  if (k === "distance") return vide(asp("per").km) ? "" : `${nb(asp("per").km)} km au plus`;
  return vide(asp("sal").vise) ? "" : `au moins ${nb(asp("sal").vise)} € net par mois`; }
function detCond(k) { const c = J.e.regl.cond[k], T = { contrat: CONTRATS, dip: DIPLOMES, permis: PERMIS }[k];
  if (T) return `<div class="jv-pl">${T.map(x => pil("ch", k + "|" + x, x, (c.ch || []).includes(x))).join("")}</div>`;
  if (k === "langue") return `<div class="jv-pl">${Object.entries(LANGUES).map(([x, t]) => pil("ch", "langue|" + x, t, (c.ch || []).includes(x))).join("")}</div>`;
  if (k === "exp") return `<div class="jv-f">L'annonce demande entre ${inp("exp|min", c.min, 2, "Années au moins")} et ${inp("exp|max", c.max, 2, "Années au plus")} ans d'expérience</div>`;
  if (k === "dates") return `<div class="jv-f">Début entre ${inp("dates|debut", c.debut, 10, "Début au plus tôt", 'type="date"')} et ${inp("dates|fin", c.fin, 10, "Début au plus tard", 'type="date"')} · durée de ${inp("dates|dmin", c.dmin, 2, "Durée minimum")} à ${inp("dates|dmax", c.dmax, 2, "Durée maximum")} mois</div>`;
  return ""; }
const conds = () => Object.keys(CONDS).filter(k => J.e.regl.cond[k]), fermes = () => conds().filter(k => J.e.regl.cond[k].n === 2);
function vCond() {
  return `<h3 class="so-h3">Tes conditions</h3><div class="k" style="font-size:14px">« Obligatoire » écarte une offre seulement si l'annonce dit clairement le contraire. « Je préfère » joue un peu sur Rapport pro. Une info absente n'écarte jamais.</div>
 <div class="so-sec"><h4>Conditions<span>offres écartées, toujours visibles</span></h4><div class="so-boite">${conds().map(k => { const n = J.e.regl.cond[k].n, t = condTxt(k), her = HERITEES.includes(k);
    return `<div class="so-li" style="display:block"><div class="jv-g"><div><b style="font-weight:500">${CONDS[k]}</b><div class="k">${esc(t) || (k === "dates" ? "Pour un stage ou un contrat court" : n ? "À remplir : sans ça, cette condition ne change rien" : "Rien de choisi")}</div></div>${seg((her ? [[0, "Peu importe"], [2, "Obligatoire"]] : [[0, "Peu importe"], [1, "Je préfère"], [2, "Obligatoire"]]).map(([i, x]) => ["cond", k + "|" + i, x, n === i]))}
  ${n && !her ? detCond(k) : ""}</div></div>`; }).join("")}</div></div>`; }

/* ----- Ce que j'ai appris de toi ----- */
async function chargerCompris() { try { J.compris = await appel("compris"); J.constat = await appel("constate"); J.mots = await appel("mots_visibles"); } catch (e) { J.compris = J.compris || []; J.constat = J.constat || {}; J.mots = J.mots || { gardes: [], refus: [], retires: [], metiers: [] }; rate(e); } if (ouverte()) M.sansPerdre ? M.sansPerdre(document.getElementById("page"), rendre) : rendre(); }
/* les mots qui servent à noter : ceux des choix acceptés dans une version, puis ceux lus dans les offres au même titre */
const listesMots = () => [["Dans les annonces que tu gardes. Ils font monter la note.", J.mots.gardes, "plus"], ["Dans les annonces que tu refuses. Ils font baisser la note.", J.mots.refus, "moins"],
  ...J.mots.metiers.map(([m, L]) => [`Dans les offres « ${esc(m)} ». Ils font monter la note des annonces qui leur ressemblent.`, L, ""])];
function vMots() { const R = J.mots.retires, L = listesMots();
  return `<div class="so-sec"><h4>Les mots que je reconnais<span>un clic sur × pour en retirer un</span></h4><div class="so-boite">${L.map(([t, W, c], i) => { if (!W.length) return ""; const n = J.motsTout[i] ? W.length : 14;
    return `<div class="jv-m"><div class="k">${t}</div><div class="ju-chips">${W.slice(0, n).map((x, k) => `<span class="ju-chip ${c}">${esc(x[1])} <a role="button" tabindex="0" title="Retirer" aria-label="Retirer ${esc(x[1])}" data-a="motMoins" data-x="${i}|${k}">×</a></span>`).join("")}${W.length > 14 ? lien("motsTout", i, J.motsTout[i] ? "En voir moins" : `Voir les ${W.length - 14} autres`) : ""}</div></div>`; }).join("") || `<div class="k">Aucun mot pour l'instant. J'en retiens quand plusieurs offres de ton métier se ressemblent, ou quand tu acceptes une nouvelle version.</div>`}
  ${R.length ? `<div class="jv-m"><div class="k">Retirés : ils ne comptent plus et ne reviendront pas seuls. Clique pour en remettre un.</div><div class="ju-chips">${R.map((x, k) => bt("motPlus", k, "+ " + esc(x[1]))).join("")}</div></div>` : ""}</div></div>`; }
async function changerMot(x, oui) { if (!x) return; try { await appel("mot_retirer", x[0], x[1], oui); J.mots = await appel("mots_visibles"); await noter(); J.apL = null; afficher(); toast(oui ? `« ${x[1]} » ne compte plus` : `« ${x[1]} » compte à nouveau`); } catch (e) { rate(e); } }
/* « Non » ne refuse que cette liste de mots, pas l'idée d'en apprendre d'autres */
async function avisMots(v) { const r = J.compris.find(x => x.id === MOTS), A = J.e.avis, vrai = A[MOTS] === 1; if (!r) return;
  try { if (v) { if (r.refuse) await appel("mots_non", false); if (vrai) delete A[MOTS]; else A[MOTS] = 1; } else { await appel("mots_non", !r.refuse); delete A[MOTS]; }
    r.refuse = v ? false : !r.refuse; await ecrire("avis", A); if (ouverte()) rendre(); } catch (e) { rate(e); } }
function vApp() { const E = J.e, T = `<h3 class="so-h3">Ce que tes choix m'ont appris</h3><div class="k" style="font-size:14px">D'après ${pl(E.total, "offre")} marquée${E.total > 1 ? "s" : ""} « Intéressé » ou « Pas pour moi ». Rien ne change sans ton accord.</div>`;
  if (!J.compris || !J.constat || !J.mots) return T + `<div class="so-sec"><span class="ju-roue"></span></div>`;
  const B = Object.entries(J.constat).sort((a, b) => b[1] - a[1]);
  const rem = x => { const v = E.avis[x.id], k = x.id.startsWith("poids:") ? x.id.slice(6) : null;
    if (k) { const n = Math.max(1, Math.min(3, asp(k).p + x.pts)); if (E.poids[k] === n) return `<span class="k">Déjà pris en compte</span>`; return bt("passer", k + "|" + n, `Passer à « ${NIV[n]} »`, "noir"); }
    if (x.id === MOTS) { if (x.place) return `<span class="k">Déjà pris en compte</span>`; const oui = v === 1 && !x.refuse;
      return `<div class="jv-oui">${bt("avisMots", "1", "C'est vrai", oui ? "noir" : "", `aria-pressed="${oui}"`)}${bt("avisMots", "", "Non", x.refuse ? "noir" : "", `aria-pressed="${!!x.refuse}"`)}${oui || x.refuse ? `<span class="k">${oui ? "Noté" : "Cette liste est oubliée"} · reclique pour annuler</span>` : ""}</div>`; }
    return `<div class="jv-oui">${bt("avis", x.id + "|1", "C'est vrai", v === 1 ? "noir" : "", `aria-pressed="${v === 1}"`)}${bt("avis", x.id + "|0", "Non", v === 0 ? "noir" : "", `aria-pressed="${v === 0}"`)}${v === 1 || v === 0 ? `<span class="k">${v ? "Noté" : "Oublié"} · reclique pour annuler</span>` : ""}</div>`; };
  return T + `<div class="so-sec"><h4>Ce qui te fait garder une offre<span>constaté</span></h4><div class="so-boite">${B.length ? `<div class="jv-ap">${B.map(([k, v]) => `<span>${NOMS[k]}</span><div class="b" role="img" aria-label="${NOMS[k]} : ${v} sur 100"><i style="width:${v}%"></i></div>`).join("")}</div>` : `<div class="k">Pas encore assez de choix : il faut au moins 5 offres gardées et 5 refusées.</div>`}</div></div>
 <div class="so-sec"><h4>Mes remarques<span>${J.compris.length || ""}</span></h4><div class="so-boite">${J.compris.map(x => `<div class="so-li"><div><b style="font-weight:500">${esc(x.t)}${x.id.startsWith("poids:") ? "" : x.s === "+" ? " : ça te plaît" : " : ça te plaît peu"}</b><div class="k">${esc(x.d)}</div></div>${rem(x)}</div>`).join("") || `<div class="k">Rien de net pour l'instant. Il faut quelques oui, quelques non, et des offres qui se ressemblent.</div>`}</div>
 <div class="k" style="margin-top:10px">Ce que tu confirmes ou refuses compte dans la prochaine version de tes notes. ${lien("vue", "prog", E.proposee ? "Voir la version prête" : "Voir où elle en est")}</div></div>${vMots()}`; }

/* ----- Tes entreprises ----- */
function vEnt() { const l = (c, nm, d) => `<div class="so-sec"><h4>${nm}<span>${J.e.regl[c].length}</span></h4><div class="so-boite"><div class="k" style="margin-bottom:10px">${d}</div><div class="ju-chips">${J.e.regl[c].map((e, i) => `<span class="ju-chip ${c === "fav" ? "plus" : "moins"}">${c === "fav" ? "★" : "✕"} ${esc(e)} <a data-a="entMoins" data-x="${c}|${i}">×</a></span>`).join("")}</div>
  <div class="ju-com" style="margin-top:12px"><input id="ju-${c}" maxlength="120" placeholder="Nom de l'entreprise">${bt("entPlus", c, "Ajouter")}</div></div></div>`;
  return `<h3 class="so-h3">Tes entreprises</h3><div class="k" style="font-size:14px">Tu peux aussi les marquer depuis une offre, à côté du nom de l'entreprise.</div>${l("fav", "Favorites", "Elles gagnent des points.")}${l("noir", "Liste noire", "Leurs offres sont toujours écartées.")}`; }

/* ----- Envoyer un retour ----- */
function vEnvoi() { const c = (k, t) => `<label><input type="checkbox" data-inc="${k}" ${J.inc[k] ? "checked" : ""}> ${t}</label>`;
  return `<h3 class="so-h3">Envoyer un retour sur le Juge</h3><div class="k" style="font-size:14px">Le Juge se trompe ? Raconte-le à l'équipe dev de Merly. Tu verras exactement ce qui part avant l'envoi.</div>
 <div class="so-sec ju-envoi"><h4>Ce qui ne va pas</h4><textarea id="ju-env-t" maxlength="300" placeholder="Explique avec tes mots, en 300 caractères. Ex. : il écarte toutes les offres à temps partiel alors que c'est ce que je cherche.">${esc(J.retour)}</textarea>${WIN ? `<div class="k">Astuce : Windows + H pour dicter.</div>` : ""}</div>
 <div class="so-sec"><h4>Ce qui part avec</h4><div class="so-boite ju-envoi">${c("r", "L'importance de tes aspects et tes conditions obligatoires")}${c("n", "Des chiffres : offres triées, écartées, nombre de retours")}${c("c", "Tes commentaires sur « ce qui change »")}
  <div class="ju-fixe">✓ Toujours envoyé : le numéro de version du Juge et de Merly.</div></div>
  <div class="k" style="margin-top:10px">Jamais ajouté : ton CV, ta commune, tes métiers, tes entreprises, tes offres, tes « pourquoi ».</div><div style="margin-top:14px">${bt("envoyer", "", "Envoyer", "noir gros")}</div></div>`; }
async function envoyer() { const t = J.retour.trim(); if (!t) { toast("Écris d'abord ce qui ne va pas"); return; } const d = [t];
  if (J.inc.n) d.push(`v${J.e.active}, ${J.e.total} retours, ${vraies().filter(triee).length} triées, ${vraies().filter(ecartee).length} écartées`);
  if (J.inc.r) d.push("aspects : " + J.e.regl.asp.map(a => a.k + a.p).join(" ") + (fermes().length ? ", obligatoires : " + fermes().join(" ") : ""));
  if (J.inc.c) { const c = Object.values(J.e.com).filter(Boolean); if (c.length) d.push("commentaires : " + c.join(" / ")); }
  try { const r = await M.retour({ type: "avis", module: ID, resultat: "juge", detail: d.join("\n") }, { force: true }); if (r && r.envoye) { J.retour = ""; rendre(); } } catch (e) { rate(e); } }

/* ---------- réglages : enregistrés tout de suite, notes refaites juste après ---------- */
let tR;
function reglage(dessin) { if (dessin !== false) rendre(); clearTimeout(tR); tR = setTimeout(async () => { tR = null; try { await ecrire("regl", J.e.regl); J.e.poids = (await appel("etat")).poids; await noter(); J.apL = null; afficher(); auto(); } catch (e) { rate(e); } }, 450); }
async function verifierVille() { const v = asp("per").ville; J.ville = null; if (v) try { const r = await appel("ville", v); if (asp("per").ville === v) J.ville = r || false; } catch (e) { rate(e); } if (ouverte() && J.vue === "asp") M.sansPerdre ? M.sansPerdre(document.getElementById("page"), rendre) : rendre(); }
function focus(id) { const i = document.getElementById(id); if (i) { i.focus(); try { i.setSelectionRange(999, 999); } catch (e) {} } }
function plusMetier() { const i = document.getElementById("ju-met"), a = asp("rap"), v = (i.value || "").trim(); if (!v) return; a.metiers = a.metiers || []; v.split(/[,;]/).map(x => x.trim()).filter(Boolean).forEach(x => { if (!a.metiers.some(y => y.toLowerCase() === x.toLowerCase())) a.metiers.push(x); }); reglage(); focus("ju-met"); }
function plusEnt(c) { const i = document.getElementById("ju-" + c), v = (i.value || "").trim(); if (!v) return; marquer(c, v, true); reglage(); focus("ju-" + c); }
/* Même règle que meme_ent() dans module.py : « Exemple » et « Exemple SAS » sont la même entreprise. */
const nomEnt = x => String(x || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().replace(/[^a-z0-9]+/g, " ").replace(/\b(sas|sarl|sa|eurl|scea|earl|gfa|sasu|snc|groupe)\b/g, " ").replace(/\s+/g, " ").trim();
const meme = (a, b) => { const x = nomEnt(a), y = nomEnt(b); return x || y ? x === y : String(a || "").trim().toLowerCase() === String(b || "").trim().toLowerCase(); };
function marquer(c, e, seul) { const R = J.e.regl, au = c === "fav" ? "noir" : "fav", la = R[c].some(x => meme(x, e)); if (la) { if (!seul) R[c] = R[c].filter(x => !meme(x, e)); return false; } R[c].push(e); R[au] = R[au].filter(x => !meme(x, e)); return true; }
function avis(cle, x) { const i = x.lastIndexOf("|"), id = x.slice(0, i), v = +x.slice(i + 1), A = J.e[cle]; if (A[id] === v) delete A[id]; else A[id] = v; return ecrire(cle, A); }

const ACTES = {
  grp(x) { J.grp[x] = !J.grp[x]; grouper(); const b = $(`.ju-gr[data-x="${x}"]`); if (b) { b.focus({ preventScroll: true }); const n = b.nextElementSibling; if (J.grp[x] && n) n.scrollIntoView({ block: "nearest" }); } },
  expirer(x) { return noterExp(x, true); }, revivre(x) { document.querySelectorAll(".ju-mod").forEach(e => e.remove()); return noterExp(x, false); },
  qPlus: fermerQ, qOui: ajouterQ, async qNon() { const d = $(".jv-q"), id = d && d.dataset.o; fermerQ(); if (id) try { await appel("metier_non", id); toast("D'accord, je ne te le redemanderai pas"); } catch (e) { rate(e); } },
  motMoins(x) { const [i, k] = x.split("|"); return changerMot(listesMots()[+i][1][+k], true); }, motPlus(x) { return changerMot(J.mots.retires[+x], false); }, motsTout(x) { J.motsTout[x] = !J.motsTout[x]; rendre(); },
  avisMots(x) { return avisMots(!!x); },
  vue(x) { J.vue = x; J.ap = null; J.apL = null; rendre(); $(".so-d").scrollTop = 0; if (x === "compris") { J.compris = J.constat = null; rendre(); chargerCompris(); } if (x === "prog" && J.e.proposee) chargerApercu(J.e.proposee.n); if (x === "asp") verifierVille(); },
  trier, voir, remettre(x) { document.querySelectorAll(".ju-mod").forEach(e => e.remove()); return remettre(x); }, sortirNoir(x) { document.querySelectorAll(".ju-mod").forEach(e => e.remove()); return sortirNoir(x); }, fermer(x, el) { el.closest(".ju-mod").remove(); },
  trivu(x) { J.triVu = x; J.triOuv = null; rendre(); }, raison(x) { J.triOuv = x; J.max = 30; rendre(); }, plus() { J.max += 50; rendre(); }, avoir() { vue($('.side .it[data-v="voir"]')); },
  calculer, appliquer() { return decider("appliquer", "Nouvelle version appliquée. Tes notes sont à jour."); }, attendre() { return decider("attendre", "La version en place ne change pas."); },
  revenir(x) { return decider("revenir", `Tu es revenu à la version ${x}. Tes notes sont recalculées.`, +x); },
  apercu(x) { J.ap = x ? +x : null; if (J.ap) return chargerApercu(J.ap); rendre(); },
  async avisC(x) { try { await avis("avisC", x); await chargerApercu(J.e.proposee.n); } catch (e) { rate(e); } }, async avis(x) { try { const p = avis("avis", x); rendre(); await p; } catch (e) { rate(e); } },
  com(x) { J.com[x] = ""; rendre(); }, async comOk(x) { J.e.com[x] = J.com[x] !== undefined ? J.com[x] : J.e.com[x]; if (!J.e.com[x]) delete J.e.com[x]; delete J.com[x]; try { await ecrire("com", J.e.com); toast("Commentaire gardé"); } catch (e) { rate(e); } rendre(); },
  metPlus: plusMetier, metMoins(x) { asp("rap").metiers.splice(+x, 1); reglage(); },
  deplier, changer() { document.querySelectorAll(".ju-mod").forEach(e => e.remove()); J.vue = "asp"; vue($('.side .it[data-v="juge"]')); verifierVille(); },
  poids(x) { const [k, n] = x.split("|"); asp(k).p = +n; J.e.poids[k] = +n; reglage(); }, dist(x) { asp("per").dist = +x; reglage(); },
  passer(x) { const [k, n] = x.split("|"); asp(k).p = J.e.poids[k] = +n; J.compris = J.compris.filter(r => r.id !== "poids:" + k); toast(`${NOMS[k]} : ${NIV[+n].toLowerCase()}`); reglage(); },
  cond(x) { const [k, n] = x.split("|"); J.e.regl.cond[k].n = +n; reglage(); }, envTout() { J.envTout = !J.envTout; J.envQ = ""; rendre(); },
  env(x) { const a = asp("per"); a.env = a.env || []; const i = a.env.indexOf(x); if (i >= 0) a.env.splice(i, 1); else if (a.env.length >= ENV_MAX) return toast("10 envies au plus : enlève-en une d'abord"); else a.env.push(x); reglage(); },
  envCat(x) { J.envCat = J.envCat === x ? null : x; rendre(); },
  ch(x) { const i = x.indexOf("|"), k = x.slice(0, i), c = J.e.regl.cond[k], v = x.slice(i + 1), j = (c.ch = c.ch || []).indexOf(v); if (j >= 0 && k === "langue" && c.ch.length < 2) return toast("Garde au moins une langue"); j < 0 ? c.ch.push(v) : c.ch.splice(j, 1); reglage(); },
  entPlus: plusEnt, entMoins(x) { const [c, i] = x.split("|"); J.e.regl[c].splice(+i, 1); reglage(); }, envoyer,
  marque(x) { const o = LISTE[SEL]; if (!o || !J.e) return; const la = marquer(x, o.e); toast(x === "fav" ? (la ? `★ ${o.e} : favorite` : "Retirée des favorites") : la ? `${o.e} : ses offres sont écartées` : "Retirée de la liste noire"); reglage(false); fiche(); } };
function clic(ev) { if (!MODULES.juge) return; const m = ev.target; if (m.classList && m.classList.contains("ju-mod")) return m.remove(); const b = m.closest && m.closest("[data-a]"); if (!b || !b.closest("#page,.ju-mod,#fiche,.jv-q,.ju-gr,.ju-xl")) return;
  if (b.closest("#page") && !ouverte()) return; if (b.closest("#fiche") && !b.closest(".ju-entb,.ju-ec,.jv-as,.ju-exp")) return;
  const f = Object.prototype.hasOwnProperty.call(ACTES, b.dataset.a) && ACTES[b.dataset.a]; if (f) f(b.dataset.x, b); }
let tP; const enAttente = {}, enVol = {};
function vider() { clearTimeout(tP); const L = Object.entries(enAttente); L.forEach(([id, t]) => { delete enAttente[id]; enVol[id] = t; }); return Promise.all(L.map(([id, t]) => appel("pourquoi", id, t).finally(() => { if (enVol[id] === t) delete enVol[id]; }))); }
function saisie(ev) { const i = ev.target; if (!J.e || !i.dataset) return;
  if (i.id === "ju-pq") { i.style.height = "auto"; i.style.height = i.scrollHeight + "px"; J.e.pq[i.dataset.o] = i.value; enAttente[i.dataset.o] = i.value; clearTimeout(tP); tP = setTimeout(() => vider().catch(rate), 700); }
  else if (i.id === "ju-envq") { J.envQ = i.value; rendre(); focus("ju-envq"); } else if (i.id === "ju-env-t") J.retour = i.value; else if (i.dataset.com) J.com[i.dataset.com] = i.value; }
function change(ev) { const i = ev.target; if (!J.e || !i.dataset) return; if (i.id === "ju-pq") { vider().catch(rate); return; } /* zone quittée : écrit tout de suite */
  if (i.dataset.val) { const [k, f] = i.dataset.val.split("|"), c = NOMS[k] ? asp(k) : J.e.regl.cond[k]; if (i.type === "date") { c[f] = i.value || ""; reglage(false); return; }
    const t = i.value.replace(/[\s\u00a0\u202f€]/g, "").replace(",", "."), n = t === "" ? null : Number(t); if (n !== null && !(n >= 0)) { toast("Écris un nombre"); i.value = vide(c[f]) ? "" : nb(c[f]); return; } c[f] = n; if (n !== null) i.value = nb(n); reglage(false); }
  else if (i.id === "ju-ville") { const a = asp("per"); a.ville = i.value.trim(); if (a.ville) a.dist = 1; reglage(false); verifierVille(); } else if (i.dataset.inc) J.inc[i.dataset.inc] = i.checked ? 1 : 0; }
function touche(ev) { if (ev.key === "Escape") { const m = $(".ju-mod"); if (m) m.remove(); else fermerQ(); return; } if (ev.key !== "Enter" && ev.key !== " ") return; const l = ev.target.closest && ev.target.closest('.jv-a .crit[role="button"]'); if (l) { ev.preventDefault(); return deplier(l.dataset.x, l); } const r = ev.target.closest && ev.target.closest('.jv-m a[role="button"]'); if (r) { ev.preventDefault(); return r.click(); } if (ev.key !== "Enter") return; const i = ev.target.id; if (i === "ju-met") plusMetier(); else if (i === "ju-q") ajouterQ(); else if (i === "ju-fav" || i === "ju-noir") plusEnt(i.slice(3)); else if (i === "ju-ville") ev.target.blur(); }

/* ---------- sur la fiche d'une offre ---------- */
function surFiche() { const o = LISTE[SEL], el = document.getElementById("fiche"); ficheVue = J.e ? vuDe(o) : null;
  if (o && o.id !== J.sel) { J.sel = o.id; if (VUE === "voir" && !J.grp.verif && aVerif(o)) { J.grp.verif = true; grouper(); } } /* on arrive sur une offre du groupe : il s'ouvre */
  if (!J.e || !o || !el || o.exemple) return;
  const q = el.querySelector(".f-hd .qui"), f = J.e.regl.fav.some(x => meme(x, o.e)), n = J.e.regl.noir.some(x => meme(x, o.e));
  if (q && o.e && o.e !== "Entreprise non précisée" && !el.querySelector(".ju-entb")) { q.insertAdjacentHTML("beforebegin", `<div class="ju-entl"><span class="ju-entb"><button class="${f ? "fav" : ""}" data-a="marque" data-x="fav" title="${f ? "Favorite · clique pour retirer" : "Entreprise favorite"}"><svg viewBox="0 0 20 20" fill="${f ? "currentColor" : "none"}" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round"><path d="M10 2.6l2.3 4.7 5.1.7-3.7 3.6.9 5.1-4.6-2.4-4.6 2.4.9-5.1L2.6 8l5.1-.7z"/></svg></button><button class="${n ? "noir" : ""}" data-a="marque" data-x="noir" title="${n ? "Liste noire · clique pour retirer" : "Liste noire : toujours écartée"}"><svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><circle cx="10" cy="10" r="7"/><path d="M5.1 14.9l9.8-9.8"/></svg></button></span></div>`); const l = el.querySelector(".ju-entl"); l.appendChild(q); q.style.marginTop = "0"; }
  const lu = triee(o) || traitee(o) ? J.v[o.id] : null, pu = el.querySelector(".chips"); if (lu && pu) pu.insertAdjacentHTML("afterbegin", puces(lu));
  if (o.statut !== "non" && !o.fin && (o.et || 0) < 2 && !expiree(o)) { const u = el.querySelector(".f-url"), h = `<button class="ju-exp" data-a="expirer" data-x="${esc(o.id)}" title="L'annonce n'est plus en ligne : range l'offre à part, tu pourras la remettre">Expirée</button>`; if (u) u.insertAdjacentHTML("afterend", h); else { const t = el.querySelector(".f-hd .titre"); if (t) t.parentElement.insertAdjacentHTML("beforeend", h); } }
  if (ecartee(o)) { const e = J.v[o.id].ec; el.querySelector(".f-hd").insertAdjacentHTML("afterend", `<div class="ju-ec"><span><b>Écartée par le tri.</b> ${esc(e[0])}${e[2] ? ` : <span class="ju-cit">« ${txt(e[2])} »</span>` : ""}</span>${btRemettre(o.id)}</div>`); }
  const v = triee(o) || traitee(o) ? J.v[o.id] : null, ap = [...el.querySelectorAll(".bloc")].find(b => /Pas encore de note/.test(b.textContent));
  if (ap && v) ap.innerHTML = `<h4>${titreNote(v.n)}<span>barres grises : toutes tes offres · noir : celle-ci</span></h4>${aspects(v)}`;
  else if (ap) ap.querySelector(".note").textContent = "Lance le tri dans la page Juge pour noter cette offre.";
  if (ap && !el.querySelector(".ju-pq")) { const t = J.e.pq[o.id] || ""; ap.insertAdjacentHTML("afterend", `<div class="ju-pq"><h4>Pour le Juge : pourquoi oui, pourquoi non ? <span style="font-family:inherit">(facultatif)</span></h4><textarea id="ju-pq" rows="1" maxlength="4000" data-o="${esc(o.id)}" placeholder="Écris en vrac, aussi long que tu veux.">${esc(t)}</textarea>${WIN ? `<div class="bas k"><span><kbd>Windows</kbd> + <kbd>H</kbd> pour dicter</span></div>` : ""}</div>`); const a = document.getElementById("ju-pq"); if (t) a.style.height = a.scrollHeight + "px"; }
  const r = el.querySelector(".regle"); if (r) r.innerHTML = `<span class="bec-pt"></span>Note calculée par des règles simples à partir de tes choix. Rien ne quitte ton ordinateur.`; }
/* un choix vient d'être fait : le garder comme retour, et dire ce que le Juge retient du « pourquoi » */
async function retour(o, avant) { if (!J.e || !o || o.exemple) return; const ap = o.statut === "non" ? false : (o.et || 0) >= 1 ? true : null; if (ap === avant) return;
  if (ap && J.v[o.id] && J.v[o.id].verif) demander(o).catch(rate); else if ($(".jv-q") && $(".jv-q").dataset.o === o.id) fermerQ();
  try { const t = (J.e.pq[o.id] || "").trim(); await vider(); const prets = J.e.retours >= J.e.besoin; await recharger(); J.compris = J.constat = null; if (!J.v[o.id]) await noter([o.id]); compteurs();
    const L = t && ap !== null ? await appel("raisons", t, ap) : []; const nouv = !prets && J.e.retours >= J.e.besoin && !J.e.proposee;
    if (ap !== null && (t || nouv)) toast((ap ? "Rangée dans « Intéressé »." : "Rangée dans « Pas pour moi ».") + (nouv ? " Le Juge a de quoi préparer une nouvelle version." : L.length ? " Le Juge retient : " + L.join(", ") + "." : " Le Juge garde tes mots.")); if (ouverte()) rendre(); } catch (e) { rate(e); } }
const choix = o => !o ? null : o.statut === "non" ? false : (o.et || 0) >= 1 ? true : null;

/* ---------- branchement, une seule fois, même si le module est réinstallé sans redémarrer ---------- */
function menu() { if ($('.side .it[data-v="juge"]')) return; const m = $('.side .it[data-v="cv"]'); if (!m) return; const r = m.cloneNode(true); r.dataset.v = "juge"; r.dataset.t = "Juge"; r.className = "it mod-juge"; r.querySelector(".lb").textContent = "Juge"; r.querySelector(".ic").innerHTML = ic(BAL).replace('"1.6"', '"1.5"');
  const n = r.querySelector(".n"); if (n) n.remove(); r.insertAdjacentHTML("beforeend", '<span class="n" id="n-juge"></span>'); m.after(r); }
function badge() { const e = document.getElementById("n-juge"); if (!e || !J.e) return; const n = aTrier().length; e.textContent = n || (J.e.proposee || J.e.retours >= J.e.besoin ? "1" : ""); }
function repartition(cle, v) { const bins = Array(20).fill(0); for (const id in J.v) { if (!J.v[id].a) continue; const x = (J.v[id].a[cle] || [])[0]; if (x != null) bins[Math.min(19, Math.floor(x / 5))]++; }
  const mx = Math.max(1, ...bins), ici = v < 0 ? -1 : Math.min(19, Math.floor(v / 5)); return `<div class="dist">${bins.map((b, i) => `<i class="${i === ici ? "ici" : ""}" style="height:${i === ici ? 100 : Math.max(8, b / mx * 100)}%"></i>`).join("")}</div>`; }
/* une note vide : « ? » dans l'aperçu des filtres et sur la carte ; une offre pas comprise passe après les offres notées, jamais devant */
const vides = h => String(h).replace(/(<span class="ap-n[^"]*">)(?:null)?(<\/span>)/g, "$1?$2").replace(/· note (?=<|·)/g, "· note ? ").replace(/(pointer-events="none">)(<\/text>)/g, "$1?$2");
const ranger = () => { const der = LISTE.filter(o => !o.exemple && o.n == null && J.v[o.id] && (triee(o) || traitee(o))); if (der.length) { const s = new Set(der); LISTE = LISTE.filter(o => !s.has(o)).concat(der.filter(o => !aVerif(o)), der.filter(aVerif)); } };
const H = { vides, ranger, grouper, expiree, auto, ecartee, surFiche, retour, choix, badge, poser, nu, clic, saisie, change, touche, repartition };
const deja = window.MerlyJuge; window.MerlyJuge = H;
H.v2 = 1;
const on = f => (...a) => { if (MODULES.juge) try { return window.MerlyJuge[f](...a); } catch (e) { console.error(e); } };
function brancher2() { if (deja && deja.v2) return; /* arrivé avec les cinq aspects : posé même si l'ancien module tournait déjà */
  const fl = filtrerVue; filtrerVue = function () { const r = fl.apply(this, arguments); on("ranger")(); return r; };
  const a0 = apercu; apercu = function () { const h = a0.apply(this, arguments); return on("vides")(h) || h; };
  const k0 = carte; carte = function () { const h = k0.apply(this, arguments); return on("vides")(h) || h; };
  const l0 = lignes; lignes = function () { const r = l0.apply(this, arguments); on("grouper")(); return r; };
  ["voir", "int"].forEach(k => { const v = VUES[k]; VUES[k] = o => v(o) && !on("expiree")(o); });
  const c0 = compteurs; compteurs = function () { c0.apply(this, arguments); on("auto")(); }; }
function brancher() { if (deja) return;
  const v0 = VUES.voir; VUES.voir = o => v0(o) && !on("ecartee")(o);
  const fl = filtrerVue; filtrerVue = function () { on("poser")(); return fl.apply(this, arguments); };
  const c0 = compteurs; compteurs = function () { c0.apply(this, arguments); on("badge")(); };
  const f0 = fiche; fiche = function () { f0.apply(this, arguments); on("surFiche")(); };
  const d0 = distrib; distrib = function (k, v) { const o = LISTE[SEL]; return MODULES.juge && (!o || !o.exemple || document.querySelector(".ju-mod")) ? window.MerlyJuge.repartition(k, v) : d0(k, v); };
  const suivre = f => function () { const o = LISTE[SEL], a = choix(o), r = f.apply(this, arguments); setTimeout(() => on("retour")(o, a), 30); return r; };
  action = suivre(action); suivant = suivre(suivant); changerEtape = suivre(changerEtape);
  const s0 = DB.sauver, t0 = DB.sauverTout; DB.sauver = function (o) { return s0.call(this, window.MerlyJuge.nu(o)); }; DB.sauverTout = function (T) { return t0.call(this, T.map(window.MerlyJuge.nu)); };
  [["click", "clic"], ["input", "saisie"], ["change", "change"], ["keydown", "touche"]].forEach(([e, f]) => document.addEventListener(e, on(f))); }

const st = document.getElementById("ju-css") || document.head.appendChild(Object.assign(document.createElement("style"), { id: "ju-css" })); st.textContent = CSS + CSS2;
brancher(); brancher2();
M.enregistrer({ id: ID, vue: "juge",
  page() { rendre(); if (J.e && !J.enc) recharger().then(() => { if (ouverte()) { rendre(); if (J.vue === "prog" && J.e.proposee && !J.apL) chargerApercu(J.e.proposee.n); if (J.vue === "compris") chargerCompris(); } }).catch(rate); },
  async demarrer() { menu(); try { J.err = ""; await recharger(); await chercherRech(); await noter(); afficher(); auto(); } catch (e) { J.err = e.message || String(e); console.error(e); if (ouverte()) rendre(); } },
  reglages(el) { el.innerHTML = `<div class="so-boite"><div class="so-li"><div><b>Les réglages du Juge sont dans sa page</b><div class="k">Ce qui compte pour toi, tes conditions, tes entreprises et l'historique des versions.</div></div><button class="bt noir" id="ju-ouvrir">Ouvrir le Juge</button></div></div>`; el.querySelector("#ju-ouvrir").onclick = () => { J.vue = "asp"; vue($('.side .it[data-v="juge"]')); }; },
  _etat: J, _trier: trier });
})();
