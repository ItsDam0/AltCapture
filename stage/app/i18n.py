"""Translations for the five UI and installer languages."""
LANGUAGES = {'es':'Español', 'en':'English', 'pt':'Português', 'fr':'Français', 'de':'Deutsch'}

# Same order as LANGUAGES. Technical abbreviations retain their standard names.
ROWS = """
mode|Modo|Mode|Modo|Mode|Modus
capture|Captura|Capture|Captura|Capture|Aufnahmequelle
record|Grabación|Recording|Gravação|Enregistrement|Aufnahme
replay|Búfer de repetición|Replay buffer|Buffer de repetição|Tampon de replay|Replay-Puffer
display|Pantalla completa|Entire display|Tela inteira|Écran entier|Ganzer Bildschirm
window|Ventana|Window|Janela|Fenêtre|Fenster
monitor|Monitor|Display|Monitor|Écran|Bildschirm
refresh|Actualizar|Refresh|Atualizar|Actualiser|Aktualisieren
video|Video|Video|Vídeo|Vidéo|Video
audio|Audio|Audio|Áudio|Audio|Audio
audio_off|Desactivado|Off|Desativado|Désactivé|Aus
audio_selected|Salida seleccionada|Selected output|Saída selecionada|Sortie sélectionnée|Gewählter Ausgang
audio_probe|Probar audio|Test audio|Testar áudio|Tester le son|Ton testen
audio_probe_play|Reproduce sonido durante la prueba.|Play some sound during the test.|Reproduza som durante o teste.|Jouez un son pendant le test.|Spiele während des Tests einen Ton ab.
audio_probe_level|Pico de audio {level}%|Peak audio level {level}%|Pico de áudio {level}%|Niveau de crête {level}%|Spitzenpegel {level}%
audio_probe_silent|No se detectó señal con estos ajustes.|No signal was detected with these settings.|Nenhum sinal detectado com estes ajustes.|Aucun signal détecté avec ces réglages.|Mit diesen Einstellungen wurde kein Signal erkannt.
audio_probe_error|No se pudo probar esta salida de audio.|This audio output could not be tested.|Não foi possível testar esta saída de áudio.|Impossible de tester cette sortie audio.|Dieser Audioausgang konnte nicht getestet werden.
buffer|Búfer|Buffer|Buffer|Tampon|Puffer
general|General|General|Geral|Général|Allgemein
settings|Ajustes|Settings|Configurações|Réglages|Einstellungen
start|Iniciar (F9)|Start (F9)|Iniciar (F9)|Démarrer (F9)|Starten (F9)
stop|Detener (F9)|Stop (F9)|Parar (F9)|Arrêter (F9)|Stoppen (F9)
save_clip|Guardar repetición (F10)|Save replay (F10)|Salvar repetição (F10)|Sauver le replay (F10)|Replay speichern (F10)
clips|Mis clips|My clips|Meus clipes|Mes clips|Meine Clips
folder|Abrir carpeta|Open folder|Abrir pasta|Ouvrir le dossier|Ordner öffnen
recover|Recuperar clips|Recover clips|Recuperar clipes|Récupérer les clips|Clips wiederherstellen
recovering|Buscando y recuperando grabaciones…|Looking for recordings to recover…|Buscando gravações para recuperar…|Recherche des enregistrements à récupérer…|Aufnahmen zur Wiederherstellung werden gesucht…
recovered|Clips recuperados en tu carpeta · {count}|Clips recovered to your folder · {count}|Clipes recuperados na sua pasta · {count}|Clips récupérés dans votre dossier · {count}|Clips im Aufnahmeordner wiederhergestellt · {count}
recover_none|No se encontraron grabaciones recuperables.|No recoverable recordings were found.|Nenhuma gravação recuperável foi encontrada.|Aucun enregistrement récupérable trouvé.|Keine wiederherstellbaren Aufnahmen gefunden.
recover_failed|Grabaciones que aún no se pudieron recuperar: {count}|Recordings that could not be recovered: {count}|Gravações que não puderam ser recuperadas: {count}|Enregistrements non récupérés : {count}|Aufnahmen, die nicht wiederhergestellt werden konnten: {count}
update_installed|Versión instalada {version}|Installed version {version}|Versão instalada {version}|Version installée {version}|Installierte Version {version}
update_check|Buscar actualizaciones|Check for updates|Buscar atualizações|Vérifier les mises à jour|Nach Updates suchen
update_releases|Versiones en GitHub|GitHub releases|Versões no GitHub|Versions sur GitHub|Versionen auf GitHub
update_checking|Consultando GitHub…|Checking GitHub…|Consultando o GitHub…|Vérification sur GitHub…|GitHub wird abgefragt…
update_available|Disponible {version}. Abre GitHub para revisar la versión.|{version} is available. Open GitHub for the release details.|{version} está disponível. Abra o GitHub para ver a versão.|La version {version} est disponible. Consultez GitHub.|{version} ist verfügbar. Details auf GitHub ansehen.
update_current|No hay una versión más nueva con instalador.|No newer version has an installer.|Não há versão mais recente com instalador.|Aucune version plus récente avec installateur.|Keine neuere Version mit Installationsprogramm.
update_error|No se pudo consultar GitHub. Inténtalo cuando tengas conexión.|GitHub could not be reached. Try again when connected.|Não foi possível consultar o GitHub. Tente com conexão.|Impossible de consulter GitHub. Réessayez avec une connexion.|GitHub ist nicht erreichbar. Erneut versuchen, wenn eine Verbindung besteht.
update_browser_error|No se pudo abrir el navegador.|The browser could not be opened.|Não foi possível abrir o navegador.|Impossible d’ouvrir le navigateur.|Der Browser konnte nicht geöffnet werden.
report|Copiar reporte|Copy report|Copiar relatório|Copier le rapport|Bericht kopieren
resolution|Altura máxima|Maximum height|Altura máxima|Hauteur maximale|Maximale Höhe
fps|FPS objetivo|Target FPS|FPS desejado|FPS cible|Ziel-FPS
preset_gameplay|Usar perfil 720p60|Use 720p60 preset|Usar perfil 720p60|Utiliser le profil 720p60|720p60-Profil verwenden
control|Control de bitrate|Rate control|Controle de taxa|Contrôle du débit|Bitratensteuerung
bitrate|Bitrate (Mbps)|Bitrate (Mbps)|Taxa (Mbps)|Débit (Mbit/s)|Bitrate (Mbit/s)
codec|Códec|Codec|Codec|Codec|Codec
encoder|Codificador de video|Video encoder|Codificador de vídeo|Encodeur vidéo|Videoencoder
backend|Método de captura|Capture method|Método de captura|Méthode de capture|Aufnahmemethode
automatic|Automático|Automatic|Automático|Automatique|Automatisch
compatible|Compatible|Compatible|Compatível|Compatible|Kompatibel
include_cursor|Incluir cursor|Include cursor|Incluir cursor|Inclure le curseur|Mauszeiger aufnehmen
vivid|Color más vivo y reducción más nítida|Vivid colors and sharper downscaling|Cores vivas e redução mais nítida|Couleurs vives et réduction plus nette|Kräftigere Farben, schärfere Skalierung
desktop_audio|Grabar sonido del PC|Record PC audio|Gravar áudio do PC|Enregistrer le son du PC|PC-Ton aufnehmen
device|Salida de audio|Audio output|Saída de áudio|Sortie audio|Audioausgabe
default_device|Predeterminada de Windows|Windows default|Padrão do Windows|Par défaut de Windows|Windows-Standard
volume|Volumen (%)|Volume (%)|Volume (%)|Volume (%)|Lautstärke (%)
delay|Retraso del audio (ms)|Audio delay (ms)|Atraso do áudio (ms)|Retard audio (ms)|Audioverzögerung (ms)
duration|Duración (s)|Duration (s)|Duração (s)|Durée (s)|Dauer (s)
limit|Tamaño máximo (MiB)|Maximum size (MiB)|Tamanho máximo (MiB)|Taille maximale (Mio)|Maximale Größe (MiB)
clear|Vaciar búfer después de guardar|Clear buffer after saving|Limpar buffer após salvar|Vider le tampon après sauvegarde|Puffer nach dem Speichern leeren
language|Idioma|Language|Idioma|Langue|Sprache
recordings|Carpeta de videos|Video folder|Pasta de vídeos|Dossier vidéo|Videoordner
choose|Elegir…|Browse…|Escolher…|Choisir…|Auswählen…
save|Guardar ajustes|Save settings|Salvar configurações|Enregistrer les réglages|Einstellungen speichern
ready|Listo|Ready|Pronto|Prêt|Bereit
starting|Preparando…|Preparing…|Preparando…|Préparation…|Wird vorbereitet…
recording|Grabando|Recording|Gravando|Enregistrement|Aufnahme läuft
low_space|Poco espacio. Guardando lo grabado…|Low disk space. Saving the capture…|Pouco espaço. Salvando a captura…|Espace faible. Enregistrement en cours…|Wenig Speicherplatz. Aufnahme wird gespeichert…
audio_interrupted|El audio se interrumpió|Audio was interrupted|O áudio foi interrompido|Le son a été interrompu|Die Tonaufnahme wurde unterbrochen
buffering|Búfer activo|Buffer active|Buffer ativo|Tampon actif|Puffer aktiv
saving|Guardando…|Saving…|Salvando…|Sauvegarde…|Wird gespeichert…
saved|Guardado|Saved|Salvo|Enregistré|Gespeichert
report_copied|Reporte copiado.|Report copied.|Relatório copiado.|Rapport copié.|Bericht kopiert.
issue|Hubo un problema|Something went wrong|Ocorreu um problema|Un problème est survenu|Ein Fehler ist aufgetreten
hotkey|Atajo ocupado|Hotkey unavailable|Atalho indisponível|Raccourci indisponible|Tastenkürzel belegt
no_window|Selecciona una ventana abierta.|Select an open window.|Selecione uma janela aberta.|Choisissez une fenêtre ouverte.|Wähle ein geöffnetes Fenster.
replay_empty|Espera unos segundos a que el búfer tenga video.|Wait a few seconds for the buffer to fill.|Aguarde alguns segundos para encher o buffer.|Attendez quelques secondes que le tampon se remplisse.|Warte kurz, bis der Puffer Videodaten enthält.
missing|Faltan archivos de AltCapture. Ejecuta el instalador de nuevo.|AltCapture files are missing. Run the installer again.|Faltam arquivos do AltCapture. Execute o instalador novamente.|Des fichiers manquent. Relancez le programme d’installation.|Dateien fehlen. Starte das Installationsprogramm erneut.
invalid|Revisa los rangos de los ajustes.|Check the settings ranges.|Verifique os limites das configurações.|Vérifiez les plages des réglages.|Prüfe die Einstellungsbereiche.
empty|Todavía no hay clips.|No clips yet.|Ainda não há clipes.|Aucun clip pour l’instant.|Noch keine Clips.
play|Reproducir|Play|Reproduzir|Lire|Wiedergeben
audio_hint|Incluye todas las apps de la salida elegida.|Includes all apps playing through the chosen output.|Inclui os apps da saída selecionada.|Inclut les apps de la sortie choisie.|Enthält alle Apps des gewählten Ausgangs.
buffer_hint|El búfer usa disco. F10 guarda los segmentos completos.|The buffer uses disk. F10 saves completed chunks.|O buffer usa disco. F10 salva os trechos completos.|Le tampon utilise le disque. F10 sauve les segments terminés.|Der Puffer nutzt Speicherplatz. F10 speichert fertige Segmente.
display_hint|Graba lo que aparezca en el monitor elegido.|Records what appears on the selected display.|Grava o que aparecer na tela selecionada.|Enregistre ce qui s’affiche sur l’écran choisi.|Zeichnet alles auf dem gewählten Bildschirm auf.
quit_wait|Detén la grabación y espera a que se guarde.|Stop recording and wait for it to save.|Pare a gravação e espere salvar.|Arrêtez et attendez la sauvegarde.|Stoppe die Aufnahme und warte auf das Speichern.
cpu_hint|CPU: H.264, máximo 540p y 30 FPS.|CPU: H.264, up to 540p and 30 FPS.|CPU: H.264, até 540p e 30 FPS.|CPU : H.264, jusqu’à 540p et 30 IPS.|CPU: H.264, bis 540p und 30 FPS.
"""

TEXT = {row[0]: dict(zip(LANGUAGES, row[1:])) for line in ROWS.strip().splitlines() if (row := line.split('|'))}


TEXT['gain'] = TEXT['volume']
TEXT['seconds'] = TEXT['duration']

def translator(language):
    return lambda key: TEXT[key].get(language) or TEXT[key]['en']
