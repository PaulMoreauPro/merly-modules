/* Module d'essai : une rubrique dans Paramètres, un bouton qui appelle sa partie Python. */
MerlyModules.enregistrer({
  id: "essai",
  reglages(el) {
    el.innerHTML = `<div class="carte"><div class="ligne"><div>Tester le module<div class="k">Le module compte tes offres avec sa partie Python, sur ton ordinateur. Rien n'est envoyé.</div></div>
      <button class="bt" id="essai-bt">Lancer le test</button></div><div class="ligne" id="essai-r" style="display:none"></div></div>`;
    el.querySelector("#essai-bt").onclick = async () => {
      const r = await MerlyModules.appeler("essai", "bonjour"), z = el.querySelector("#essai-r");
      z.style.display = "";
      z.innerHTML = r.erreur ? `<span>Souci : ${MerlyModules.esc(r.erreur)}</span>`
        : `<span>✓ Le module marche. Il voit <b>${r.ok.offres}</b> offre${r.ok.offres>1?"s":""} et <b>${r.ok.candidatures}</b> candidature${r.ok.candidatures>1?"s":""}. Test lancé ${r.ok.fois} fois.</span>`;
    };
  }
});
