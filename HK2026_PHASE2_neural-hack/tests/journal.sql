-- Contrôle sans aucune écriture sur le journal opérationnel.
BEGIN;
DO $$
BEGIN
 IF has_table_privilege('operateur','decisions','UPDATE')
 OR has_table_privilege('operateur','decisions','DELETE')
 OR has_table_privilege('operateur','decisions','TRUNCATE')
 OR NOT has_table_privilege('operateur','decisions','INSERT')
 OR has_table_privilege('lecteur','decisions','INSERT')
 THEN RAISE EXCEPTION 'Droits incorrects'; END IF;
END $$;
CREATE TEMP TABLE decisions (LIKE public.decisions INCLUDING ALL);
CREATE TRIGGER essai BEFORE INSERT OR UPDATE OR DELETE ON decisions
FOR EACH ROW EXECUTE FUNCTION sceller();
INSERT INTO decisions(contexte,tableau,proposition,decision,accord,auteur,motif,version)
SELECT 'test','D3','test','test',false,'test','test','test' FROM generate_series(1,2);
DO $$
BEGIN
 IF (SELECT count(*) FROM decisions a JOIN decisions b ON a.empreinte=b.precedent)<>1
 THEN RAISE EXCEPTION 'Chaînage interrompu'; END IF;
 BEGIN
  UPDATE decisions SET motif='modifié';
  RAISE EXCEPTION 'Contrôle inactif';
 EXCEPTION WHEN raise_exception THEN
  IF SQLERRM <> 'Journal en ajout seul' THEN RAISE; END IF;
 END;
END $$;
ROLLBACK;
-- Recalcul en lecture seule. Les horodatages du déclencheur sont en UTC.
SET TIME ZONE 'UTC';
DO $$
BEGIN
 IF EXISTS (
  SELECT 1 FROM (
   SELECT d.precedent,d.empreinte,
          lag(d.empreinte,1,repeat('0',64)) OVER(ORDER BY d.id) AS attendu,
          encode(digest((to_jsonb(d)-'empreinte')::text,'sha256'),'hex') AS calcul
    FROM public.decisions d
  ) x WHERE x.attendu<>x.precedent OR x.calcul<>x.empreinte
 ) THEN RAISE EXCEPTION 'Journal incohérent'; END IF;
END $$;
SELECT count(*) AS decisions_verifiees FROM public.decisions;
