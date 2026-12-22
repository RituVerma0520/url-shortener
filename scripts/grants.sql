GRANT SELECT ON url_mappings TO url_reader;
GRANT SELECT, INSERT ON url_mappings, idempotency_records TO url_writer;
GRANT USAGE ON SEQUENCE shortcode_sequence TO url_writer;
GRANT DELETE ON idempotency_records TO url_writer;
