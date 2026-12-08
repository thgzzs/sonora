"""Offline translations for Sonora's interface. Catalog and settings keys stay stable."""

from PySide6.QtCore import QCoreApplication, QTranslator

LANGUAGES = {"en": "English", "pt-BR": "Português (Brasil)"}

PORTUGUESE = {
    "Music server": "Servidor de música",
    "Music servers": "Servidores de música",
    "Music servers…": "Servidores de música…",
    "Connect music server": "Conectar servidor de música",
    "Connect music server…": "Conectar servidor de música…",
    "Sign in…": "Entrar…",
    "Sign in to music server": "Entrar no servidor de música",
    "Server name": "Nome do servidor",
    "Server address": "Endereço do servidor",
    "Username": "Nome de usuário",
    "Password": "Senha",
    "Remember in system credential store": "Salvar no gerenciador de credenciais do sistema",
    "Enter the server password.": "Digite a senha do servidor.",
    "Enter a name and username for this server.": "Informe um nome e um usuário para o servidor.",
    "Could not connect. Check the server address and sign-in, then retry.":
        "Não foi possível conectar. Confira o endereço e as credenciais e tente novamente.",
    "The password is available for this session. The system store was unavailable.":
        "A senha está disponível nesta sessão. O gerenciador de credenciais estava indisponível.",
    "Search songs on this server": "Buscar músicas neste servidor",
    "Enter a title, artist or album and press Return.": "Digite um título, artista ou álbum e pressione Enter.",
    "No results on this music server.": "Nenhum resultado neste servidor de música.",
    "Load cover": "Carregar capa",
    "Catalog format": "Formato no catálogo",
    "Music server track": "Faixa do servidor de música",
    "Original audio requested": "Áudio original solicitado",
    "Stream": "Transmissão",
    "Retry server track": "Tentar reproduzir a faixa novamente",
    "Connecting to the music server…": "Conectando ao servidor de música…",
    "The music server track could not play. Retry it or choose Next.":
        "Não foi possível reproduzir a faixa do servidor. Tente novamente ou escolha Próxima.",
    "The music server connection timed out. Retry it or choose Next.":
        "A conexão com o servidor expirou. Tente novamente ou escolha Próxima.",
    "Sign in to this music server from Now Playing or Track details.":
        "Entre neste servidor de música em Em reprodução ou nos detalhes da faixa.",
    "The music server could not be reached. Check its address and connection.":
        "O servidor de música está inacessível. Confira o endereço e a conexão.",
    "The music server rejected the sign-in or access to this item.":
        "O servidor de música recusou as credenciais ou o acesso a este item.",
    "This item is no longer available on the music server.": "Este item não está mais disponível no servidor de música.",
    "This playlist has no local file entries to export.": "Esta playlist não tem arquivos locais para exportar.",
    "{count} server track(s) omitted.": "Faixas de servidor omitidas: {count}.",
    "Online lookup": "Consulta online",
    "Look up details…": "Consultar detalhes…",
    "Find cover…": "Buscar capa…",
    "Find lyrics…": "Buscar letras…",
    "Choose a MusicBrainz release": "Escolher uma edição no MusicBrainz",
    "Preview library details": "Revisar detalhes da biblioteca",
    "Open stream URL…": "Abrir URL de transmissão…",
    "Saved stations…": "Estações salvas…",
    "Find Internet radio…": "Buscar rádio online…",
    "Radio bookmarks…": "Músicas marcadas no rádio…",
    "Live": "Ao vivo",
    "Live Internet radio": "Rádio online ao vivo",
    "Live · plays until stopped": "Ao vivo · toca até você parar",
    "Retry station": "Tentar estação novamente",
    "Save station": "Salvar estação",
    "Station name": "Nome da estação",
    "Station saved.": "Estação salva.",
    "Resume ReplayGain analysis": "Retomar análise ReplayGain",
    "This backup contains {tracks:,} tracks and {playlists:,} playlists.":
        "Este backup contém {tracks:,} faixas e {playlists:,} playlists.",
    "Include similar matches": "Incluir resultados semelhantes",
    "Similar titles, artists, albums or paths": "Títulos, artistas, álbuns ou caminhos semelhantes",
    'Try artist:"Miles Davis", path:"Live Demos", codec:FLAC, or rating:4+':
        'Tente artist:"Miles Davis", path:"Live Demos", codec:FLAC ou rating:4+',
    "Undo last saved playlist edit": "Desfazer a última alteração salva na playlist",
    "Saved playlist edit undone.": "Alteração salva na playlist desfeita.",
    "The playlist changed while it was being edited.": "A playlist mudou enquanto estava sendo editada.",
    "The saved playlist edit could not be undone.": "Não foi possível desfazer a alteração salva na playlist.",
    "Settings": "Configurações", "Appearance": "Aparência", "Audio": "Áudio",
    "Audio output": "Saída de áudio", "Equalizer": "Equalizador", "Desktop": "Área de trabalho",
    "Shortcuts": "Atalhos", "Keyboard shortcuts": "Atalhos de teclado", "Language": "Idioma",
    "Theme": "Tema", "Dark": "Escuro", "Light": "Claro", "Density": "Espaçamento",
    "Cozy": "Confortável", "Compact": "Compacto", "Interface text size": "Tamanho do texto",
    "Accent": "Cor de destaque", "Accent color": "Cor de destaque", "Custom color…": "Cor personalizada…",
    "Theme default": "Padrão do tema", "Lavender": "Lavanda", "Sea glass": "Verde-mar", "Sky": "Azul-céu", "Amber": "Âmbar",
    "Rose": "Rosa", "Mint": "Menta", "Navigation": "Navegação", "Visible pages": "Páginas visíveis",
    "Appearance preset": "Predefinição de aparência", "Import preset": "Importar tema",
    "Export preset": "Exportar tema", "Import appearance preset": "Importar predefinição de aparência",
    "Export appearance preset": "Exportar predefinição de aparência", "Apply changes": "Aplicar alterações",
    "Cancel": "Cancelar", "Close": "Fechar", "Done": "Concluir", "Back to player": "Voltar ao player",
    "System default": "Padrão do sistema", "Device": "Dispositivo", "Source buffering": "Buffer da fonte",
    "Automatic": "Automático", "Source buffering. Audio-device latency is independent.":
        "Buffer da fonte. A latência do dispositivo de áudio é independente.",
    "Normalize playback volume": "Normalizar o volume de reprodução", "Prefer album gain": "Preferir ganho do álbum",
    "Preamp": "Pré-amplificação", "Stereo balance": "Balanço estéreo",
    "Show spectrum in Now Playing": "Mostrar espectro na reprodução", "Spectrum preset": "Predefinição do espectro",
    "Minimal · 16 bands": "Simples · 16 bandas", "Classic · 32 bands": "Clássico · 32 bandas",
    "Detailed · 64 bands": "Detalhado · 64 bandas", "Graphic equalizer": "Equalizador gráfico",
    "Preset": "Predefinição", "Custom": "Personalizado", "Flat": "Neutro", "Warm": "Quente",
    "Bright": "Brilhante", "Vocal presence": "Presença vocal",
    "The GStreamer equalizer plug-in is unavailable.": "O plugin de equalização do GStreamer não está disponível.",
    "Always on top": "Sempre no topo", "Show notification-area controls": "Mostrar controles na área de notificação",
    "Keep playing when the window is closed": "Continuar tocando ao fechar a janela",
    "Reduce motion": "Reduzir animações", "Show waveform in the playback timeline": "Mostrar forma de onda na linha do tempo",
    "Library and backup": "Biblioteca e backup", "Mini player": "Miniplayer", "Focus": "Foco",
    "Return to library": "Voltar à biblioteca", "Full screen": "Tela cheia", "Focus view": "Modo foco",
    "Search": "Buscar", "Add files": "Adicionar arquivos", "Play on/off": "Reproduzir ou pausar",
    "Raise volume": "Aumentar volume", "Lower volume": "Diminuir volume", "Show queue": "Mostrar fila",
    "Home": "Início", "Songs": "Músicas", "Albums": "Álbuns", "Artists": "Artistas", "Genres": "Gêneros",
    "Folders": "Pastas", "Favorites": "Favoritas", "Listening history": "Histórico de reprodução",
    "Recently played": "Reproduzidas recentemente", "Duplicates": "Duplicadas", "Missing": "Indisponíveis",
    "COLLECTION": "COLEÇÃO", "PLAYLISTS": "PLAYLISTS", "New playlist": "Nova playlist",
    "Search your music": "Buscar na biblioteca", "Add music": "Adicionar músicas", "Back": "Voltar",
    "Forward": "Avançar", "Toggle navigation": "Mostrar ou ocultar navegação", "Close navigation": "Fechar navegação",
    "Toggle now playing": "Mostrar ou ocultar reprodução", "Now playing": "Em reprodução", "Playing": "Reprodução",
    "Queue": "Fila", "Lyrics": "Letras", "Playback queue": "Fila de reprodução", "Choose output device": "Escolher saída de áudio",
    "Close equalizer": "Fechar equalizador",
    "Pinned": "Fixados", "Edit pins": "Editar itens fixados", "Remove pin": "Remover item fixado",
    "Pin to Home": "Fixar no início", "Unpin from Home": "Desafixar do início",
    "Previous track": "Faixa anterior", "Next track": "Próxima faixa", "Play": "Reproduzir", "Pause": "Pausar",
    "Play or pause": "Reproduzir ou pausar", "Play / pause": "Reproduzir / pausar", "Shuffle": "Aleatório", "Repeat": "Repetir",
    "Favorite": "Favorita", "Add to favorites": "Adicionar às favoritas", "Remove favorite": "Remover das favoritas",
    "Volume": "Volume", "Mute": "Silenciar", "Unmute": "Restaurar som", "Mute or unmute": "Silenciar ou restaurar som",
    "Source format and signal path": "Formato da fonte e caminho do sinal",
    "Playback position": "Posição da reprodução", "Use the arrow keys to seek by five seconds.": "Use as setas para avançar ou voltar cinco segundos.",
    "Enter or leave full-screen player": "Entrar ou sair da tela cheia", "More player controls": "Mais controles",
    "Nothing playing": "Nada em reprodução", "Choose a track from your library": "Escolha uma faixa da biblioteca",
    "Open track details": "Abrir detalhes da faixa", "Unknown artist": "Artista desconhecido", "Unknown album": "Álbum desconhecido",
    "TITLE": "TÍTULO", "ARTIST": "ARTISTA", "ALBUM": "ÁLBUM", "TIME": "DURAÇÃO",
    "File missing": "Arquivo ausente", "Location unavailable": "Local indisponível",
    "Minimize window": "Minimizar janela", "Maximize window": "Maximizar janela", "Restore window": "Restaurar janela",
    "Close window": "Fechar janela", "Send Sonora to the notification area": "Enviar Sonora para a área de notificação",
    "Overview": "Visão geral", "Your library": "Sua biblioteca", "Recently added albums": "Álbuns adicionados recentemente",
    "Recently played tracks": "Faixas reproduzidas recentemente", "Recently added tracks": "Faixas adicionadas recentemente",
    "View all": "Ver tudo", "View songs": "Ver músicas", "Play all": "Reproduzir tudo", "Artwork view": "Visualização por capas",
    "Manage playlist": "Gerenciar playlist", "Find tracks in this playlist": "Buscar faixas nesta playlist",
    "Sort by title": "Ordenar por título", "Sort by artist": "Ordenar por artista", "Sort by album": "Ordenar por álbum",
    "Sort by date added": "Ordenar por data de adição", "Sort by last played": "Ordenar pela última reprodução",
    "Sort by play count": "Ordenar pelo número de reproduções", "Sort by duration": "Ordenar por duração",
    "Track sort order": "Ordem das faixas", "Tracks": "Faixas", "Playlist": "Playlist", "Smart playlist": "Playlist inteligente",
    "track": "faixa", "tracks": "faixas", "album": "álbum", "albums": "álbuns", "Unavailable track": "Faixa indisponível",
    "Make this library yours": "Monte sua biblioteca",
    "Add audio files or a music folder to start listening. Your files stay where they are.":
        "Adicione arquivos de áudio ou uma pasta de músicas. Seus arquivos continuam no mesmo local.",
    "CONTINUE LISTENING": "CONTINUE OUVINDO", "LATEST ADDITION": "ADICIONADO RECENTEMENTE",
    "Signal path": "Caminho do sinal", "Audio settings": "Configurações de áudio", "Up next": "A seguir",
    "Output format unavailable": "Formato da saída indisponível", "Negotiated sink input unavailable": "Formato negociado indisponível",
    "Close panel": "Fechar painel", "Spectrum analyzer": "Analisador de espectro", "Clear": "Limpar",
    "Choose a track to see its artwork and audio details.": "Escolha uma faixa para ver a capa e os detalhes do áudio.",
    "Your queue is empty. Open a track’s menu to add it.": "A fila está vazia. Adicione faixas pelo menu de cada música.",
    "Move queue item up": "Mover item para cima na fila", "Move queue item down": "Mover item para baixo na fila",
    "Remove queue item": "Remover item da fila", "Repeat off": "Repetição desativada",
    "Queue actions": "Ações da fila", "Clear queue": "Limpar fila",
    "Undo queue removal": "Desfazer remoção da fila", "Save queue as playlist…": "Salvar fila como playlist…",
    "Move selection up": "Mover seleção para cima", "Move selection down": "Mover seleção para baixo",
    "Remove selection": "Remover seleção", "Unavailable track": "Faixa indisponível",
    "No available tracks in the queue.": "Não há faixas disponíveis na fila.",
    "Drag tracks here or add them from a track menu.": "Arraste faixas para cá ou adicione pelo menu da faixa.",
    "Drag tracks here. Alt+Up and Alt+Down move the selection. Delete removes it.":
        "Arraste faixas para cá. Alt+Seta para cima ou para baixo move a seleção. Delete remove a seleção.",
    "Repeat queue": "Repetir fila", "Repeat track": "Repetir faixa",
    "Show Sonora": "Mostrar Sonora", "Quit": "Sair", "Track details": "Detalhes da faixa", "Rate track…": "Avaliar faixa…",
    "Play next": "Reproduzir a seguir", "Add to queue": "Adicionar à fila", "Add to playlist": "Adicionar à playlist",
    "Choose track artwork…": "Escolher capa da faixa…", "Restore original artwork": "Restaurar capa original",
    "New playlist…": "Nova playlist…", "Edit file tags…": "Editar tags do arquivo…", "Open containing folder": "Abrir pasta do arquivo",
    "Analyze selected tracks": "Analisar faixas selecionadas", "Analyze this album": "Analisar este álbum",
    "Preview writing ReplayGain tags…": "Revisar gravação de tags ReplayGain…", "Review replacement…": "Revisar substituição…",
    "Add audio files…": "Adicionar arquivos de áudio…", "Add a music folder…": "Adicionar pasta de músicas…",
    "Play file…": "Reproduzir arquivo…",
    "Music locations and backup": "Locais de músicas e backup", "Music locations": "Locais de músicas",
    "Missing files": "Arquivos indisponíveis", "Add a folder": "Adicionar pasta", "Stop watching selected": "Parar de monitorar seleção",
    "Relink selected…": "Revincular seleção…", "Verify files": "Verificar arquivos", "Prune artwork": "Limpar capas",
    "Relink folder…": "Revincular pasta…", "Review folder relink": "Revisar vínculo da pasta",
    "Original folder": "Pasta original", "Replacement folder": "Pasta substituta",
    "Choose the replacement music folder": "Escolher a pasta de músicas substituta",
    "Retry availability": "Verificar disponibilidade novamente", "Locate folder…": "Localizar pasta…",
    "Ready to relink": "Prontos para revincular",
    "Files missing in the replacement folder": "Arquivos ausentes na pasta substituta",
    "Conflicting or unverified matches": "Correspondências conflitantes ou não verificadas",
    "Apply relink": "Aplicar vínculo", "Relinking canceled.": "Revinculação cancelada.",
    "Relinking music files…": "Revinculando arquivos de música…",
    "Checking replacement folder…": "Verificando a pasta substituta…",
    "files relinked": "arquivos revinculados", "left for review": "aguardam revisão",
    "Export library backup…": "Exportar backup da biblioteca…", "Restore library backup…": "Restaurar backup da biblioteca…",
    "Preview tag changes": "Revisar alterações de tags", "Save tags": "Salvar tags", "Review replacement": "Revisar substituição",
    "Relink track": "Revincular faixa", "Cancel library work": "Cancelar trabalho na biblioteca",
    "The selected output device is unavailable.": "O dispositivo de saída selecionado não está disponível.",
    "Settings were unchanged because a keyboard shortcut is invalid or duplicated.":
        "As configurações foram mantidas porque há um atalho inválido ou duplicado.",
    "The selected track is unavailable. Check its music location.": "A faixa selecionada está indisponível. Verifique o local do arquivo.",
    "Finishing background work before closing…": "Finalizando tarefas em segundo plano antes de fechar…",
    "Show spectrum behind the track title": "Mostrar espectro atrás do título da faixa",
    "Muted": "Silenciado", "App volume": "Volume do aplicativo", "Balance": "Balanço",
    "GStreamer → system audio": "GStreamer → áudio do sistema",
    "No albums in your library.": "Não há álbuns na biblioteca.",
    "Nothing to show in this collection.": "Não há itens nesta coleção.",
    "No matching tracks.": "Nenhuma faixa encontrada.", "No tracks to show.": "Não há faixas para mostrar.",
    "Page {page}": "Página {page}", "FEATURED ARTISTS": "ARTISTAS EM DESTAQUE",
    'Try artist:"Miles Davis", codec:FLAC, year:1959, or rating:4+':
        'Tente artist:"Miles Davis", codec:FLAC, year:1959 ou rating:4+',
    "Page ": "Página ",
    "No local lyrics for this track.": "Esta faixa não tem letras locais.",
    "Lyrics appear here when a track has embedded lyrics, or a matching .lrc or .txt file.":
        "As letras aparecem aqui quando estão na faixa ou em um arquivo .lrc ou .txt correspondente.",
    "Played tracks will appear here.": "As faixas reproduzidas aparecerão aqui.",
    "Listening events, newest first": "Histórico de reprodução, dos mais recentes aos mais antigos",
    "Rate track": "Avaliar faixa", "Rating (0 clears it)": "Avaliação (0 remove a avaliação)",
    "Search this playlist": "Buscar nesta playlist", "Title, artist, or search filters": "Título, artista ou filtros de busca",
    "Choose artwork": "Escolher capa", "Images (*.jpg *.jpeg *.png *.webp *.bmp)": "Imagens (*.jpg *.jpeg *.png *.webp *.bmp)",
    "Import playlist…": "Importar playlist…", "Rescan music folders": "Reexaminar pastas de músicas",
    "Find exact duplicate files…": "Encontrar arquivos idênticos…",
    "Music locations and backup…": "Locais de músicas e backup…",
    "Add audio files": "Adicionar arquivos de áudio", "Add a music folder": "Adicionar uma pasta de músicas",
    "Audio files ({extensions});;All files (*)": "Arquivos de áudio ({extensions});;Todos os arquivos (*)",
    "Audio files ({extensions})": "Arquivos de áudio ({extensions})",
    "Choose the replacement audio file": "Escolher o arquivo de áudio substituto",
    "Export Sonora backup": "Exportar backup do Sonora", "Restore library backup": "Restaurar backup da biblioteca",
    "Sonora backup (*.zip)": "Backup do Sonora (*.zip)", "Backup failed": "Falha ao criar o backup",
    "Music scan running": "Verificação de músicas em andamento",
    "Wait for the music scan to finish before restoring a backup.": "Aguarde o fim da verificação antes de restaurar um backup.",
    "Replace the current library index, playlists and settings with this backup?":
        "Substituir o índice da biblioteca, as playlists e as configurações por este backup?",
    "Restore failed": "Falha na restauração", "The backup database is damaged.": "O banco de dados do backup está danificado.",
    "This file does not contain a Sonora library.": "Este arquivo não contém uma biblioteca do Sonora.",
    "New smart playlist…": "Nova playlist inteligente…", "Name": "Nome",
    "Smart playlist rules": "Regras da playlist inteligente", "Value": "Valor",
    "Include tracks that match every rule.": "Incluir faixas que correspondam a todas as regras.",
    "Date required": "Data obrigatória", "Use YYYY-MM-DD with ≥ or ≤.": "Use AAAA-MM-DD com ≥ ou ≤.",
    "Numeric value required": "Valor numérico obrigatório",
    "Use a number. Duration is in milliseconds, sample rate in hertz, and date fields use Unix nanoseconds.":
        "Use um número. A duração é em milissegundos, a taxa de amostragem em hertz e as datas em nanossegundos Unix.",
    "Import playlist": "Importar playlist", "Export playlist": "Exportar playlist",
    "Rename playlist": "Renomear playlist", "Delete playlist": "Excluir playlist",
    "Delete “{name}”?": "Excluir “{name}”?", "Playlist folder": "Pasta de playlists",
    "Folder name (blank moves to the top level)": "Nome da pasta (deixe em branco para mover ao nível principal)",
    "Rename…": "Renomear…", "Move to folder…": "Mover para pasta…",
    "Choose playlist artwork…": "Escolher capa da playlist…", "Restore default artwork": "Restaurar capa padrão",
    "Edit smart rules…": "Editar regras inteligentes…", "Reorder or remove tracks…": "Reordenar ou remover faixas…",
    "Duplicate": "Duplicar", "Export…": "Exportar…", "Delete…": "Excluir…",
    "Drag tracks to reorder them.": "Arraste as faixas para reordená-las.",
    "Edit audio file tags": "Editar tags de áudio", "Keep current values": "Manter valores atuais",
    "Check tag values": "Verificar valores das tags", "Before and after tag values": "Valores das tags antes e depois das alterações",
    "Preview page": "Página de revisão",
    "Playback could not start. Check the audio device and installed decoders.":
        "Não foi possível iniciar a reprodução. Verifique o dispositivo de áudio e os decodificadores instalados.",
    "Audio output failed. Using the system default.": "Falha na saída de áudio. Usando o padrão do sistema.",
    "Audio output disconnected. Using the system default.": "Saída de áudio desconectada. Usando o padrão do sistema.",
    "Saved output unavailable. Using the system default.": "Saída salva indisponível. Usando o padrão do sistema.",
}

MESSAGES = {"pt-BR": PORTUGUESE}


def translate(language, text):
    return MESSAGES.get(language, {}).get(text, text)


QT_PORTUGUESE = {
    "Music server": "Servidor de música",
    "Music servers": "Servidores de música",
    "Music servers…": "Servidores de música…",
    "Connect music server": "Conectar servidor de música",
    "Connect music server…": "Conectar servidor de música…",
    "Sign in…": "Entrar…",
    "Sign in to music server": "Entrar no servidor de música",
    "Server name": "Nome do servidor",
    "Server address": "Endereço do servidor",
    "Username": "Nome de usuário",
    "Password": "Senha",
    "Remember in system credential store": "Salvar no gerenciador de credenciais do sistema",
    "Enter the server password.": "Digite a senha do servidor.",
    "Enter a name and username for this server.": "Informe um nome e um usuário para o servidor.",
    "Could not connect. Check the server address and sign-in, then retry.":
        "Não foi possível conectar. Confira o endereço e as credenciais e tente novamente.",
    "The password is available for this session. The system store was unavailable.":
        "A senha está disponível nesta sessão. O gerenciador de credenciais estava indisponível.",
    "Search songs on this server": "Buscar músicas neste servidor",
    "Enter a title, artist or album and press Return.": "Digite um título, artista ou álbum e pressione Enter.",
    "No results on this music server.": "Nenhum resultado neste servidor de música.",
    "Load cover": "Carregar capa",
    "Catalog format": "Formato no catálogo",
    "Music server track": "Faixa do servidor de música",
    "Original audio requested": "Áudio original solicitado",
    "Stream": "Transmissão",
    "Retry server track": "Tentar reproduzir a faixa novamente",
    "Connecting to the music server…": "Conectando ao servidor de música…",
    "The music server track could not play. Retry it or choose Next.":
        "Não foi possível reproduzir a faixa do servidor. Tente novamente ou escolha Próxima.",
    "The music server connection timed out. Retry it or choose Next.":
        "A conexão com o servidor expirou. Tente novamente ou escolha Próxima.",
    "Sign in to this music server from Now Playing or Track details.":
        "Entre neste servidor de música em Em reprodução ou nos detalhes da faixa.",
    "The music server could not be reached. Check its address and connection.":
        "O servidor de música está inacessível. Confira o endereço e a conexão.",
    "The music server rejected the sign-in or access to this item.":
        "O servidor de música recusou as credenciais ou o acesso a este item.",
    "This item is no longer available on the music server.": "Este item não está mais disponível no servidor de música.",
    "This playlist has no local file entries to export.": "Esta playlist não tem arquivos locais para exportar.",
    "{count} server track(s) omitted.": "Faixas de servidor omitidas: {count}.",
    "Open": "Abrir", "&Open": "&Abrir", "Save": "Salvar", "&Save": "&Salvar", "Cancel": "Cancelar",
    "Close": "Fechar", "Apply": "Aplicar", "Reset": "Redefinir", "Yes": "Sim", "&Yes": "&Sim", "No": "Não",
    "&No": "&Não", "Help": "Ajuda", "Retry": "Tentar novamente", "Ignore": "Ignorar", "Discard": "Descartar",
    "Select a Directory": "Escolher uma pasta", "Choose": "Escolher", "Computer": "Computador",
    "Look in:": "Local:", "File &name:": "&Nome do arquivo:", "Files of type:": "Tipo de arquivo:",
    "Files of &type:": "&Tipo de arquivo:", "All Files (*)": "Todos os arquivos (*)", "New Folder": "Nova pasta",
    "List View": "Lista", "Detail View": "Detalhes", "Parent Directory": "Pasta anterior",
    "Create New Folder": "Criar pasta", "Select Color": "Escolher cor", "Basic colors": "Cores básicas",
    "Custom colors": "Cores personalizadas", "Add to Custom Colors": "Adicionar às cores personalizadas",
}


class PopupTranslator(QTranslator):
    def isEmpty(self):
        return False

    def translate(self, context, sourceText, disambiguation=None, n=-1):
        if context in ("QPlatformTheme", "QFileDialog", "QDialogButtonBox", "QColorDialog", "QMessageBox"):
            return QT_PORTUGUESE.get(sourceText)
        return None


def apply_popup_language(language):
    app = QCoreApplication.instance()
    current = getattr(app, "sonora_popup_translator", None)
    if language == "pt-BR" and current is None:
        app.sonora_popup_translator = PopupTranslator(app)
        app.installTranslator(app.sonora_popup_translator)
    elif language != "pt-BR" and current is not None:
        app.removeTranslator(current)
        current.deleteLater()
        app.sonora_popup_translator = None
