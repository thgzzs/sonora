"""Browse online sources in the main player pane."""
from __future__ import annotations

from PySide6.QtCore import QSignalBlocker, Qt
from PySide6.QtWidgets import QFormLayout, QFrame, QGridLayout, QLineEdit, QScrollArea, QStackedWidget, QWidget

from .audius import Audius, PROFILE
from .lookup import InlineLookup
from .online import online_client
from .radio import ask_station, catalog_station, radio_bookmarks, stream_candidates
from .server_browser import ServerBrowser, server_session, sign_in
from .ui import CONTENT_MARGINS, ActionGrid, ChoiceBox, TrackModel, WheelScroll, button, chosen, label, stack, table


class ExplorePage(QScrollArea):
    def __init__(self, host):
        super().__init__(host)
        self.host = host
        self.pages = {}
        self.tabs = {}
        self.sources = {}
        self.source_id = PROFILE.id
        self.setWidgetResizable(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        WheelScroll(self, host.motion_enabled)
        body = QWidget()
        body.setObjectName("content")
        self.setWidget(body)
        layout = stack(body, margins=CONTENT_MARGINS, spacing=15)
        host.heading(layout, "Explore", subtitle="")
        for name in ("Discover", "Radio", "Music servers"):
            self.tabs[name] = button(host.text(name), lambda _checked=False, name=name: self.switch(name), style="tab")
        tabs = QFrame()
        tabs.setObjectName("tabs")
        tabs.setMaximumWidth(host.ui_size(485))
        stack(tabs, margins=3).addWidget(ActionGrid(list(self.tabs.values())))
        layout.addWidget(tabs)
        self.deck = QStackedWidget()
        self.deck.setObjectName("exploreDeck")
        panel = QFrame()
        panel.setObjectName("glassPanel")
        inside = stack(panel, margins=12, spacing=9)
        self.source_row = QWidget()
        source_tools = stack(self.source_row, horizontal=True, spacing=8)
        source_tools.addWidget(label(host.text("Search source"), "muted"))
        self.source_picker = ChoiceBox()
        self.source_picker.setAccessibleName(host.text("Search source"))
        self.source_picker.setMaximumWidth(host.ui_size(285))
        self.source_picker.currentIndexChanged.connect(self.pick_source)
        source_tools.addWidget(self.source_picker, 1)
        source_tools.addStretch(1)
        inside.addWidget(self.source_row)
        inside.addWidget(self.deck, 1)
        layout.addWidget(panel, 1)
        self.switch("Discover")

    def switch(self, name):
        if name != "Discover" and "Discover" in self.pages and self.deck.currentWidget() is self.pages["Discover"]:
            self.pages["Discover"].cancel_request()
        if name not in self.pages:
            if name == "Discover":
                self.host.db.save_music_server(PROFILE)
                page = ServerBrowser(self.host, Audius(online_client(self.host)), "", discovery=True, embedded=True)
                self.sources[PROFILE.id] = page
            elif name == "Radio":
                page = RadioPage(self.host)
            else:
                page = ServersPage(self.host)
            self.pages[name] = page
            self.deck.addWidget(page)
        for other, control in self.tabs.items():
            chosen(control, other == name)
        self.deck.setCurrentWidget(self.pages[name])
        self.source_row.setVisible(name == "Discover")
        if name == "Discover":
            self.refresh_sources()
        self.refresh_local()

    def refresh_sources(self):
        profiles = self.host.db.music_servers()
        if self.source_id != PROFILE.id and not any(profile.id == self.source_id for profile in profiles):
            self.sources[self.source_id].cancel_request()
            self.source_id = PROFILE.id
            self.pages["Discover"] = self.sources[PROFILE.id]
            self.deck.setCurrentWidget(self.pages["Discover"])
        with QSignalBlocker(self.source_picker):
            self.source_picker.clear()
            self.source_picker.addItem(PROFILE.name, PROFILE.id)
            for profile in profiles:
                self.source_picker.addItem(profile.name, profile.id)
            self.source_picker.setCurrentIndex(max(0, self.source_picker.findData(self.source_id)))

    def pick_source(self, _index):
        key = self.source_picker.currentData()
        previous = self.sources[self.source_id]
        if not key or key == self.source_id:
            return
        page = self.sources.get(key)
        if page is None:
            profile = next((profile for profile in self.host.db.music_servers() if profile.id == key), None)
            client = server_session(self.host, profile) if profile else None
            if client is None:
                self.refresh_sources()
                return
            page = ServerBrowser(self.host, client, "", embedded=True, search_only=True)
            self.sources[key] = page
            self.deck.addWidget(page)
        previous.cancel_request()
        self.source_id = key
        self.pages["Discover"] = page
        self.deck.setCurrentWidget(page)
        page.refresh_local()

    def refresh_local(self):
        current = self.deck.currentWidget()
        if current is not None:
            current.refresh_local()

    def search_online(self, query):
        self.switch("Discover")
        page = self.pages["Discover"]
        page.query.setText(query)
        page.submit_search()

    def open_server(self, *, connect=False, server_id="", album_id=""):
        self.switch("Music servers")
        page = self.pages["Music servers"]
        if connect:
            page.connect_server()
        elif server_id:
            page.open_profile(server_id, album_id)


class RadioPage(QWidget):
    def __init__(self, host):
        super().__init__(host)
        self.host = host
        self.client = online_client(host)
        self.lookup = InlineLookup(self)
        self.keys = None  # None displays the stations saved in this profile.
        self.tracks = []
        self.layout = stack(self, spacing=8)
        self.search = QLineEdit()
        self.search.setPlaceholderText(host.text("Search station name"))
        self.search.setAccessibleName(host.text("Station name"))
        self.search.setMaxLength(100)
        self.search.returnPressed.connect(self.search_stations)
        search_row = QWidget()
        line = stack(search_row, horizontal=True, spacing=6)
        line.addWidget(self.search, 1)
        line.addWidget(button(host.text("Find stations"), self.search_stations, style="primary"))
        self.layout.addWidget(search_row)
        filters = QFrame()
        form = QFormLayout(filters)
        form.setContentsMargins(0, 0, 0, 0)
        form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapLongRows)
        self.filters = {}
        for key, title in (("country", "Country"), ("language", "Language"), ("tag", "Genre")):
            entry = QLineEdit()
            entry.setMaxLength(80)
            entry.returnPressed.connect(self.search_stations)
            form.addRow(host.text(title), entry)
            self.filters[key] = entry
        filters.hide()
        self.layout.addWidget(filters)
        self.tools((
            ("Station filters", lambda: filters.setVisible(not filters.isVisible())),
            ("Saved stations", self.saved),
            ("Open stream URL…", self.open_stream),
            ("Radio bookmarks…", lambda: radio_bookmarks(host)),
        ))
        self.status = label("", "muted")
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        self.status.setWordWrap(True)
        self.layout.addWidget(self.status)
        results = QWidget()
        self.results = stack(results, spacing=3)
        results.setMinimumHeight(host.ui_size(116))
        self.layout.addWidget(results, 1)
        self.cancel = button(host.text("Cancel"), self.cancel_search, style="flat")
        self.cancel.hide()
        self.layout.addWidget(self.cancel)
        self.tools((
            ("Play", lambda: self.selected(lambda tracks: host.play_track(tracks[0].id))),
            ("Check connection", lambda: self.selected(lambda tracks: self.check_station(tracks[0]))),
            ("Favorite", lambda: self.selected(lambda tracks: host.toggle_favorite(tracks[0].id))),
            ("Rate track", lambda: self.selected(lambda tracks: host.rate_track(tracks[0]))),
            ("More actions", self.more),
        ))
        self.listing = self.model = None
        self.refresh_local()

    def tools(self, entries):
        controls = [button(self.host.text(name), action, style="flat") for name, action in entries]
        self.layout.addWidget(ActionGrid(controls, columns=len(controls)))

    def search_stations(self):
        criteria = {name: entry.text().strip() for name, entry in self.filters.items()}
        criteria["name"] = self.search.text().strip()
        if not any(criteria.values()):
            self.status.setText(self.host.text("Enter a station name or filter."))
            return
        self.status.setText(self.host.text("Finding radio stations…"))
        self.cancel.show()

        def finished(results, error):
            self.cancel.hide()
            if results is None:
                self.status.setText(self.host.text(error))
                return
            self.keys = results
            self.status.setText(self.host.text("Search results" if self.keys else "No stations matched. Try a different name."))
            self.refresh_local()

        def request(stop):
            hits = self.client.stations(criteria, stop)
            return [key for hit in hits if not stop.is_set() and (key := catalog_station(self.host.db, hit))]

        self.lookup.start(request, finished)

    def check_station(self, track):
        self.status.setText(self.host.text("Checking the station address…"))
        self.cancel.show()

        def finished(result, error):
            self.cancel.hide()
            self.status.setText(self.host.text(error or "The station responded. Select Play to test its audio."))

        self.lookup.start(lambda _stop: stream_candidates(track.path, probe_only=True), finished)

    def cancel_search(self):
        self.lookup.cancel()
        self.cancel.hide()
        self.status.clear()

    def saved(self):
        self.cancel_search()
        self.keys = None
        self.refresh_local()

    def open_stream(self):
        key = ask_station(self.host, saved=True)
        if key is not None:
            self.host.play_track(key)
            self.saved()

    def refresh_local(self):
        if self.keys is None:
            tracks = self.host.db.stations()
        else:
            lookup = self.host.db.track_map(self.keys)
            tracks = [lookup[key] for key in self.keys if key in lookup]
        if self.listing and tracks == self.tracks:
            self.model.set_active(self.host.queue.current)
            return
        key = None
        if self.listing and (old := self.model.track_at(self.listing.currentIndex().row())):
            key = old.id
        self.host.empty(self.results)
        self.tracks = tracks
        self.listing = self.model = None
        if not tracks:
            hint = label(self.host.text("Saved stations appear here. Try a search or open a direct stream URL."), "muted")
            hint.setWordWrap(True)
            self.results.addWidget(hint)
            self.results.addStretch(1)
            return
        self.model = TrackModel(lambda offset, limit, count=False: len(tracks) if count else tracks[offset:offset + limit],
                                self.host.art, self.host.colors(), active=self.host.queue.current, translate=self.host.text,
                                show_track_credit=False)
        self.listing = table(self.model, self.host.settings.get("density") == "Compact")
        self.model.setParent(self.listing)
        self.listing.setColumnHidden(2, True)
        self.listing.setColumnHidden(3, True)
        self.listing.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.listing.customContextMenuRequested.connect(lambda point: self.host.track_menu(self.listing, self.model, point))
        self.listing.activated.connect(lambda index: self.host.play_track(tracks[index.row()].id))
        self.results.addWidget(self.listing)
        WheelScroll(self.listing, self.host.motion_enabled)
        self.listing.selectRow(next((i for i, track in enumerate(tracks) if track.id == key), 0))

    def selected(self, action):
        if self.listing:
            chosen_rows = sorted(index.row() for index in self.listing.selectionModel().selectedRows())
            if chosen_rows:
                action([self.tracks[row] for row in chosen_rows])

    def more(self):
        if self.listing and self.listing.currentIndex().isValid():
            self.host.track_menu(self.listing, self.model, self.listing.visualRect(self.listing.currentIndex()).center())


class ServersPage(QWidget):
    def __init__(self, host):
        super().__init__(host)
        self.host = host
        self.browser = None
        self.layout = stack(self, spacing=8)
        tools = QGridLayout()
        self.select = ChoiceBox()
        self.select.setAccessibleName(host.text("Music server"))
        tools.addWidget(self.select, 0, 0, 1, 2)
        self.browse = button(host.text("Browse server"), lambda: self.open_profile(self.select.currentData()), style="primary")
        tools.addWidget(self.browse, 1, 0)
        tools.addWidget(button(host.text("Connect music server…"), self.connect_server, style="flat"), 1, 1)
        self.layout.addLayout(tools)
        self.body = QWidget()
        self.contents = stack(self.body, spacing=5)
        self.layout.addWidget(self.body, 1)
        hint = label(host.text("Open your own library from a Navidrome music server."), "muted")
        hint.setWordWrap(True)
        self.contents.addWidget(hint)
        self.contents.addStretch(1)
        self.refresh_servers()

    def refresh_servers(self, key=None):
        key = key or self.select.currentData()
        self.select.clear()
        for profile in self.host.db.music_servers():
            self.select.addItem(profile.name, profile.id)
        if key:
            self.select.setCurrentIndex(max(0, self.select.findData(key)))
        self.browse.setEnabled(self.select.count() > 0)

    def open_profile(self, key, album_id=""):
        profile = next((profile for profile in self.host.db.music_servers() if profile.id == key), None)
        if profile is not None and (client := server_session(self.host, profile)):
            self.show_client(client, album_id)

    def connect_server(self):
        if client := sign_in(self.host):
            self.show_client(client, "")

    def show_client(self, client, album_id):
        self.refresh_servers(client.profile.id)
        if self.browser:
            self.browser.cancel_request()
        self.host.empty(self.contents)
        self.browser = ServerBrowser(self.host, client, album_id, embedded=True)
        self.contents.addWidget(self.browser, 1)

    def refresh_local(self):
        if self.browser:
            self.browser.refresh_local()
