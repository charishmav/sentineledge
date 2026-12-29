CREATE TABLE sites(name text PRIMARY KEY, active boolean NOT NULL DEFAULT true);
CREATE TABLE events(site text REFERENCES sites, id text, ts float8, kind text, ip text, port int);
CREATE UNIQUE INDEX ON events(site, id);
CREATE INDEX ON events(site, ts);
CREATE TABLE alerts(site text REFERENCES sites, ts float8, type text, ip text);
