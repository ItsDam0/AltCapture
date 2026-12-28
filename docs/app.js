const original = Object.fromEntries([...document.querySelectorAll('[data-i]')].map(n => [n.dataset.i, n.textContent]));
const strings = {
  es: { ...original, copied: 'Formato copiado.', select: 'Formato seleccionado. Pulsa Ctrl + C para copiarlo.' },
  en: {
    skip:'Skip to content',download:'Download',support:'Support',lead:'Record gameplay and save replays on your PC. The installer includes everything you need to use it offline.',
    downloadWin:'Download for Windows x64',size:'.exe installer · 60 MB',zip:'Download ZIP alternative',
    faqTitle:'Before you record',q1:'Which PCs are supported?',a1:'AltCapture is made for 64-bit Windows 10 and 11. Automatic encoding checks Intel Quick Sync, NVIDIA NVENC and AMD AMF. With H.264 it can use the CPU if hardware encoding is unavailable.',
    q2:'How do I record and save a replay?',a2:'Choose Recording or Buffer, then press F9 to start or stop. In Buffer mode, press F10 to save a replay while you keep playing.',
    q3:'Where are my videos saved?',a3:'The default folder is Videos › AltCapture. You can change it during installation or in Settings. Recordings are saved locally.',
    q4:'What if the installer fails?',a4:'Try the ZIP and extract all files before starting the installer. If the warning comes back, include its exact text in your report.',
    service:'Customer support',supportText:'If something fails, prepare a report to share with AltF4 or the Lost Souls community. Include the version, your GPU and the Windows message.',
    copy:'Copy report template',template:'Version: AltCapture 0.6.1 Beta\nWindows and GPU:\nStep that failed:\nExact message:\nSaved FPS, if you have a clip:',
    developer:'Developer',independent:'Solo developer and maintainer of AltCapture.',community:'Core community',communityText:'The project community for testing and ideas.',
    collaborators:'Collaborators',project:'Project',release:'Beta release',bugs:'Report a problem',privacy:'Privacy',privacyText:'Your recordings stay on your PC. Sharing a clip or report is optional.',
    copied:'Report template copied.',select:'Template selected. Press Ctrl + C to copy it.',
  },
  pt: {
    skip:'Pular para o conteúdo',download:'Download',support:'Suporte',lead:'Grave suas partidas e salve replays no PC. O instalador inclui tudo o que você precisa para usar offline.',
    downloadWin:'Baixar para Windows x64',size:'Instalador .exe · 60 MB',zip:'Baixar alternativa ZIP',
    faqTitle:'Antes de gravar',q1:'Quais PCs são compatíveis?',a1:'O AltCapture foi feito para Windows 10 e 11 de 64 bits. O modo automático testa Intel Quick Sync, NVIDIA NVENC e AMD AMF. Com H.264, pode usar a CPU se o hardware não estiver disponível.',
    q2:'Como gravo e salvo um replay?',a2:'Selecione Gravação ou Buffer e pressione F9 para iniciar ou parar. No modo Buffer, pressione F10 para salvar o replay durante a partida.',
    q3:'Onde ficam os vídeos?',a3:'A pasta padrão é Vídeos › AltCapture. Você pode alterá-la na instalação ou nas Configurações. As gravações são salvas localmente.',
    q4:'O que fazer se o instalador falhar?',a4:'Teste o ZIP e extraia todos os arquivos antes de abrir o instalador. Se o aviso aparecer de novo, inclua o texto exato no relatório.',
    service:'Atendimento ao cliente',supportText:'Se houver um erro, prepare um relatório para AltF4 ou para a comunidade Lost Souls. Inclua a versão, sua GPU e a mensagem do Windows.',
    copy:'Copiar modelo de relatório',template:'Versão: AltCapture 0.6.1 Beta\nWindows e GPU:\nEtapa que falhou:\nMensagem exata:\nFPS salvos, se houver vídeo:',
    developer:'Desenvolvedor',independent:'Único desenvolvedor e mantenedor do AltCapture.',community:'Comunidade base',communityText:'Comunidade do projeto para testes e ideias.',
    collaborators:'Colaboradores',project:'Projeto',release:'Versão beta',bugs:'Relatar um problema',privacy:'Privacidade',privacyText:'As gravações ficam no seu PC. Compartilhar um vídeo ou relatório é opcional.',
    copied:'Modelo copiado.',select:'Modelo selecionado. Pressione Ctrl + C para copiar.',
  },
  fr: {
    skip:'Aller au contenu',download:'Téléchargement',support:'Assistance',lead:'Enregistrez vos parties et gardez vos replays sur votre PC. Le programme d’installation contient tout le nécessaire pour utiliser AltCapture hors ligne.',
    downloadWin:'Télécharger pour Windows x64',size:'Installateur .exe · 60 Mo',zip:'Télécharger le ZIP',
    faqTitle:'Avant d’enregistrer',q1:'Quels PC sont compatibles ?',a1:'AltCapture fonctionne sur Windows 10 et 11 en 64 bits. Le mode automatique teste Intel Quick Sync, NVIDIA NVENC et AMD AMF. En H.264, le processeur peut prendre le relais.',
    q2:'Comment enregistrer et sauvegarder un replay ?',a2:'Choisissez Enregistrement ou Tampon, puis appuyez sur F9 pour démarrer ou arrêter. En mode Tampon, appuyez sur F10 pour sauvegarder un replay pendant la partie.',
    q3:'Où sont enregistrées les vidéos ?',a3:'Le dossier par défaut est Vidéos › AltCapture. Vous pouvez le modifier pendant l’installation ou dans Réglages. Les vidéos sont stockées localement.',
    q4:'Que faire si l’installateur échoue ?',a4:'Essayez le fichier ZIP et extrayez tous les fichiers avant de lancer l’installation. Si l’avertissement revient, copiez son texte exact dans votre rapport.',
    service:'Assistance utilisateur',supportText:'En cas de problème, préparez un rapport pour AltF4 ou la communauté Lost Souls. Indiquez la version, votre carte graphique et le message de Windows.',
    copy:'Copier le modèle de rapport',template:'Version : AltCapture 0.6.1 Beta\nWindows et carte graphique :\nÉtape du problème :\nMessage exact :\nIPS enregistrées, si une vidéo est disponible :',
    developer:'Développeur',independent:'Seul développeur et mainteneur d’AltCapture.',community:'Communauté principale',communityText:'La communauté du projet pour les essais et les idées.',
    collaborators:'Collaborateurs',project:'Projet',release:'Publication de la bêta',bugs:'Signaler un problème',privacy:'Confidentialité',privacyText:'Les enregistrements restent sur votre PC. Le partage d’une vidéo ou d’un rapport est facultatif.',
    copied:'Modèle de rapport copié.',select:'Modèle sélectionné. Appuyez sur Ctrl + C pour le copier.',
  },
  de: {
    skip:'Zum Inhalt springen',download:'Download',support:'Hilfe',lead:'Nimm deine Spiele auf und speichere Replays auf deinem PC. Das Installationsprogramm enthält alles für die Offline-Nutzung.',
    downloadWin:'Für Windows x64 herunterladen',size:'.exe-Installation · 60 MB',zip:'ZIP-Alternative herunterladen',
    faqTitle:'Vor der Aufnahme',q1:'Welche PCs werden unterstützt?',a1:'AltCapture ist für Windows 10 und 11 mit 64 Bit gedacht. Der Automatikmodus prüft Intel Quick Sync, NVIDIA NVENC und AMD AMF. Bei H.264 kann alternativ die CPU genutzt werden.',
    q2:'Wie nehme ich auf und speichere ein Replay?',a2:'Wähle Aufnahme oder Replay-Puffer. F9 startet und stoppt. Im Puffer-Modus speichert F10 das Replay, während du weiterspielst.',
    q3:'Wo werden die Videos gespeichert?',a3:'Standardmäßig unter Videos › AltCapture. Den Ordner kannst du bei der Installation oder in den Einstellungen ändern. Aufnahmen werden lokal gespeichert.',
    q4:'Was mache ich bei einem Installationsfehler?',a4:'Lade die ZIP-Datei herunter und entpacke alle Dateien vor der Installation. Wenn die Warnung erneut erscheint, gib den genauen Wortlaut in deinem Bericht an.',
    service:'Anwenderhilfe',supportText:'Wenn ein Fehler auftritt, erstelle einen Bericht für AltF4 oder die Lost Souls-Community. Nenne Version, Grafikkarte und die Windows-Meldung.',
    copy:'Berichtsvorlage kopieren',template:'Version: AltCapture 0.6.1 Beta\nWindows und Grafikkarte:\nSchritt mit Fehler:\nGenaue Meldung:\nGespeicherte FPS, falls Video vorhanden:',
    developer:'Entwickler',independent:'Alleiniger Entwickler und Maintainer von AltCapture.',community:'Projekt-Community',communityText:'Die Community des Projekts für Tests und Ideen.',
    collaborators:'Mitwirkende',project:'Projekt',release:'Beta-Version',bugs:'Problem melden',privacy:'Datenschutz',privacyText:'Aufnahmen bleiben auf deinem PC. Das Teilen eines Clips oder Berichts ist freiwillig.',
    copied:'Berichtsvorlage kopiert.',select:'Vorlage markiert. Drücke Strg + C zum Kopieren.',
  },
};

let language = 'es';
const buttons = document.querySelectorAll('[data-lang]');
const feedback = document.querySelector('#copy-feedback');
const report = document.querySelector('#report-template');

function setLanguage(lang) {
  if (!Object.hasOwn(strings, lang)) return;
  language = lang;
  document.documentElement.lang = lang === 'pt' ? 'pt-BR' : lang === 'es' ? 'es-MX' : lang;
  for (const element of document.querySelectorAll('[data-i]')) {
    element.textContent = strings[lang][element.dataset.i] ?? original[element.dataset.i];
  }
  for (const button of buttons) button.setAttribute('aria-pressed', String(button.dataset.lang === lang));
  feedback.textContent = '';
}

for (const button of buttons) button.addEventListener('click', () => {
  setLanguage(button.dataset.lang);
  const url = new URL(location.href);
  url.searchParams.set('lang', language);
  history.replaceState(null, '', url);
});
setLanguage(new URLSearchParams(location.search).get('lang') ?? 'es');

document.querySelector('#copy-report').addEventListener('click', async () => {
  try {
    await navigator.clipboard.writeText(report.textContent.trim());
    feedback.textContent = strings[language].copied;
  } catch {
    const selection = window.getSelection();
    if (selection) {
      const range = document.createRange();
      range.selectNodeContents(report);
      selection.removeAllRanges();
      selection.addRange(range);
    }
    feedback.textContent = strings[language].select;
  }
});
