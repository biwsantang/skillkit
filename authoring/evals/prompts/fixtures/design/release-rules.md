# Release rules
The release check receives a base tag, target ref and notes file. Removed settings and manual migrations need upgrade notes. Example: in v2 the legacy CACHE_PATH setting is replaced by CACHE_DIR; existing installations must update the environment. The draft skill writes notes. Reviewers never tag or publish.
