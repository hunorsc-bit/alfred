-- Zeus Ügyfelek: alaptáblák (a meglévő adat megmarad: IF NOT EXISTS)
CREATE TABLE IF NOT EXISTS clients(
  id INTEGER PRIMARY KEY, name TEXT NOT NULL, company TEXT DEFAULT '', email TEXT DEFAULT '', phone TEXT DEFAULT '',
  tax_id TEXT DEFAULT '', note TEXT DEFAULT '', created TEXT NOT NULL, updated TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS clients_name ON clients(name);
CREATE TABLE IF NOT EXISTS prices(
  id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE, name TEXT NOT NULL, unit TEXT DEFAULT 'db',
  net TEXT NOT NULL, vat INTEGER NOT NULL DEFAULT 27, updated TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS quotes(
  id INTEGER PRIMARY KEY, number TEXT NOT NULL UNIQUE, client_id INTEGER, created TEXT NOT NULL, valid_until TEXT,
  items TEXT NOT NULL, net TEXT NOT NULL, vat TEXT NOT NULL, gross TEXT NOT NULL, file TEXT, status TEXT DEFAULT 'tervezet');
