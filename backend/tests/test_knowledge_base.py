from backend.service_lookup import all_services

REQUIRED={"id","name","aliases","state","eligibility","documents","steps","where_to_apply","fee","typical_time","helpline","source_url","last_verified_date"}
def test_all_services_have_required_fields_and_sources():
    services=all_services(); assert len(services)==8
    assert len({s["id"] for s in services})==8
    for s in services:
        assert REQUIRED <= s.keys(),s["id"]
        assert s["source_url"].startswith("https://"),s["id"]
        assert s["documents"] and s["steps"]
        assert s["where_to_apply"]["offline"] and s["where_to_apply"]["portal"]
