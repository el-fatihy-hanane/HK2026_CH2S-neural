#!/bin/sh
set -eu
psql -X -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" <<'SQL'
CREATE EXTENSION IF NOT EXISTS pgcrypto;
DO $roles$
BEGIN
 EXECUTE format('CREATE ROLE operateur LOGIN PASSWORD %L',pg_read_file('/console/password'));
 EXECUTE format('CREATE ROLE lecteur LOGIN PASSWORD %L',pg_read_file('/reader/password'));
END
$roles$;
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
CREATE TABLE analyses (
 id text PRIMARY KEY, created_at timestamptz DEFAULT now(), version text NOT NULL,
 overview jsonb NOT NULL, days jsonb NOT NULL
);
CREATE TABLE decisions (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 contexte text NOT NULL REFERENCES analyses(id), tableau text CHECK (tableau IN ('D1','D2','D3','D4')),
 event_id text, proposition text NOT NULL, decision text NOT NULL,
 accord boolean NOT NULL, auteur text NOT NULL, motif text NOT NULL,
 quand timestamptz NOT NULL DEFAULT clock_timestamp(), version text NOT NULL,
 precedent text NOT NULL, empreinte text NOT NULL
);
CREATE FUNCTION sceller() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF TG_OP <> 'INSERT' THEN RAISE EXCEPTION 'Journal en ajout seul'; END IF;
 NEW.quand := clock_timestamp();
 NEW.precedent := COALESCE((SELECT empreinte FROM decisions ORDER BY id DESC LIMIT 1),repeat('0',64));
 NEW.empreinte := encode(digest((to_jsonb(NEW)-'empreinte')::text,'sha256'),'hex');
 RETURN NEW;
END $$;
CREATE TRIGGER garde BEFORE INSERT OR UPDATE OR DELETE ON decisions
FOR EACH ROW EXECUTE FUNCTION sceller();
GRANT SELECT,INSERT ON analyses,decisions TO operateur;
GRANT UPDATE(created_at,overview) ON analyses TO operateur;
CREATE VIEW synthese AS SELECT * FROM analyses ORDER BY created_at DESC LIMIT 1;
CREATE VIEW activite AS SELECT contexte, tableau,decision,quand,event_id IS NOT NULL AS alerte FROM decisions;
GRANT SELECT ON synthese,activite TO lecteur;
SQL
touch "$PGDATA/.hk_charge"
