"""Transport saved radio stations between profiles without connecting to them."""
from contextlib import closing

from .portable import add_station, directory_key, radio_address, read_document, text, write_document

FORMAT = "stoctave-stations"
LIMIT = 1000


def read_stations(path):
    doc = read_document(path)
    if (not isinstance(doc, dict) or doc.get("format") != FORMAT or type(doc.get("version")) is not int
            or doc["version"] != 1 or not isinstance(rows := doc.get("stations"), list) or len(rows) > LIMIT):
        raise ValueError("Choose a version 1 Stoctave station list with at most 1,000 entries.")
    stations = []
    for row in rows:
        if not isinstance(row, dict) or not (name := text(row.get("title"), 150)):
            raise ValueError("Every station needs a name.")
        directory = directory_key(row.get("directory"))
        url = radio_address(row.get("url"))
        if not directory and not url:
            raise ValueError("Every station needs a Radio Browser ID or a public stream address without a query or credentials.")
        stations.append(dict(title=name, directory=directory, url=url if not directory else ""))
    return stations


def import_stations(catalog, stations, stopped):
    if stopped():
        return None
    with closing(catalog.connect()) as db, db:
        db.execute("BEGIN IMMEDIATE")
        ids = set()
        for station in stations:
            if stopped():
                db.rollback()
                return None
            ids.add(add_station(db, station))
        return len(ids)


def export_stations(catalog, destination, stopped):
    rows = catalog.query("""SELECT name,url,directory_id FROM radio_stations WHERE saved=1
        ORDER BY name COLLATE NOCASE,id LIMIT ?""", (LIMIT + 1,))
    if len(rows) > LIMIT:
        raise ValueError("Station lists support at most 1,000 stations.")
    portable = []
    for name, url, key in rows:
        directory = directory_key(key)
        address = radio_address(url) if not directory else ""
        if directory or address:
            portable.append(dict(title=name, directory=directory, url=address))
    if not write_document(destination, {"format": FORMAT, "version": 1, "stations": portable}, stopped):
        return None
    return len(portable), len(rows) - len(portable)
