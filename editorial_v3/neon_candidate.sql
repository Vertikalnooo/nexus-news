-- Candidate only. Run on isolated PostgreSQL first. Never run using n8n owner credential.
-- Existing nexus.drafts is read-only to the new gateway; results are append-only.
BEGIN;
CREATE SCHEMA nexus_editorial_v3;
CREATE ROLE nexus_editorial_writer NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOREPLICATION;
REVOKE ALL ON SCHEMA nexus_editorial_v3 FROM PUBLIC;
CREATE TABLE nexus_editorial_v3.translation_results (
  source_url text PRIMARY KEY REFERENCES nexus.drafts(url),
  request_id text NOT NULL UNIQUE CHECK (request_id ~ '^[A-Za-z0-9_-]{20,80}$'),
  original_title text NOT NULL CHECK (char_length(original_title) BETWEEN 1 AND 500),
  translated_title text NOT NULL CHECK (char_length(translated_title) BETWEEN 1 AND 1000),
  provider text NOT NULL DEFAULT 'google_apps_script_languageapp' CHECK (provider='google_apps_script_languageapp'),
  status text NOT NULL DEFAULT 'editorial_hold' CHECK (status='editorial_hold'),
  publication_enabled boolean NOT NULL DEFAULT false CHECK (NOT publication_enabled),
  sent boolean NOT NULL DEFAULT false CHECK (NOT sent),
  review_required boolean NOT NULL DEFAULT true CHECK (review_required),
  created_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
REVOKE ALL ON nexus_editorial_v3.translation_results FROM PUBLIC;
CREATE FUNCTION nexus_editorial_v3.pending()
RETURNS TABLE(source_url text, original_title text)
LANGUAGE sql SECURITY DEFINER STABLE SET search_path=pg_catalog AS $$
 SELECT d.url, d.payload->>'original_title'
 FROM nexus.drafts d
 WHERE d.payload->>'status'='editorial_hold'
 AND d.payload->'publication_enabled'='false'::jsonb
 AND d.payload->'sent'='false'::jsonb
 AND d.payload->'review_required'='true'::jsonb
 AND NOT (d.payload ? 'google_translation')
 AND NOT EXISTS (SELECT 1 FROM nexus_editorial_v3.translation_results r WHERE r.source_url=d.url)
 ORDER BY d.url LIMIT 30
$$;
CREATE FUNCTION nexus_editorial_v3.store_translation(p_url text,p_id text,p_original text,p_translation text)
RETURNS boolean LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog AS $$
DECLARE n integer;
BEGIN
  IF p_url IS NULL OR p_id IS NULL OR p_original IS NULL OR p_translation IS NULL
      OR p_id !~ '^[A-Za-z0-9_-]{20,80}$'
      OR char_length(p_original) NOT BETWEEN 1 AND 500
      OR char_length(p_translation) NOT BETWEEN 1 AND 1000
      OR p_translation !~ '[А-Яа-яЁё]'
      OR p_translation ~ '[<>[:cntrl:]]'
  THEN RAISE EXCEPTION 'invalid translation' USING ERRCODE='22023'; END IF;
  -- Locks source row against a concurrent status change until write commits.
  PERFORM 1 FROM nexus.drafts d
  WHERE d.url=p_url AND d.payload->>'original_title'=p_original
    AND d.payload->>'status'='editorial_hold'
    AND d.payload->'publication_enabled'='false'::jsonb
    AND d.payload->'sent'='false'::jsonb
    AND d.payload->'review_required'='true'::jsonb
    AND NOT (d.payload ? 'google_translation')
  FOR SHARE;
  IF NOT FOUND THEN RAISE EXCEPTION 'source not eligible' USING ERRCODE='22023'; END IF;
  INSERT INTO nexus_editorial_v3.translation_results(source_url,request_id,original_title,translated_title)
  VALUES (p_url,p_id,p_original,p_translation)
  ON CONFLICT DO NOTHING;
  GET DIAGNOSTICS n=ROW_COUNT;
  IF n=1 THEN RETURN true; END IF;
  IF EXISTS(SELECT 1 FROM nexus_editorial_v3.translation_results r
    WHERE r.source_url=p_url AND r.request_id=p_id AND r.original_title=p_original AND r.translated_title=p_translation)
    THEN RETURN false; END IF;
  RAISE EXCEPTION 'conflicting request' USING ERRCODE='23505';
END
$$;
REVOKE ALL ON FUNCTION nexus_editorial_v3.pending() FROM PUBLIC;
REVOKE ALL ON FUNCTION nexus_editorial_v3.store_translation(text,text,text,text) FROM PUBLIC;
GRANT USAGE ON SCHEMA nexus_editorial_v3 TO nexus_editorial_writer;
GRANT EXECUTE ON FUNCTION nexus_editorial_v3.pending() TO nexus_editorial_writer;
GRANT EXECUTE ON FUNCTION nexus_editorial_v3.store_translation(text,text,text,text) TO nexus_editorial_writer;
COMMIT;
-- Separate reviewed provisioning: LOGIN role with dedicated credential, exact membership,
-- no broad public/inherited grants, no owner, TLS verification. No password in this file.
-- The result is a draft claim, not proof of Google provenance. Verify gateway independently.
