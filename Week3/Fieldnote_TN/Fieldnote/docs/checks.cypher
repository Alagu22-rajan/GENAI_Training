// Existing Aura database
MATCH (s:Scheme) RETURN count(s), count(s.embedding), collect(DISTINCT size(s.embedding));
SHOW VECTOR INDEXES;
MATCH (s:Scheme)-[e]->() RETURN type(e), count(*);
MATCH (s:Scheme) WITH s.source_url AS url, count(*) AS n WHERE n>1 RETURN url,n;
MATCH (s:Scheme) WHERE NOT (s)-->() RETURN s.name;
// Managed snapshots
MATCH (s:TNScheme) RETURN s.version,count(s);
MATCH (c:TNChunk) WHERE NOT (c)-[:PART_OF]->(:TNScheme) RETURN count(c);
