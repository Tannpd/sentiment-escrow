import pytest
import json

def test_initial_state(direct_deploy):
    # Deploy contract and check initial count is 0
    contract = direct_deploy("contracts/sentiment_escrow.py", sdk_version="v0.2.16")
    assert contract.get_total_records() == 0

def test_input_validation(direct_deploy, direct_vm):
    contract = direct_deploy("contracts/sentiment_escrow.py", sdk_version="v0.2.16")
    
    # Test empty submission_text
    with pytest.raises(Exception) as excinfo:
        contract.evaluate_submission("", "melancholy")
    assert "submission_text must not be empty" in str(excinfo.value)
    
    # Test empty target_emotion
    with pytest.raises(Exception) as excinfo:
        contract.evaluate_submission("Some creative writing...", "")
    assert "target_emotion must not be empty" in str(excinfo.value)

def test_evaluate_submission_happy_path(direct_deploy, direct_vm):
    contract = direct_deploy("contracts/sentiment_escrow.py", sdk_version="v0.2.16")
    
    # Mock LLM verdict
    direct_vm.mock_llm(
        r".*",
        '{"verdict": "MATCH", "confidence": 95, "literary_analysis": "The text effectively builds tension and fear using short, clipped sentences and eerie vocabulary, successfully Evoking suspense."}'
    )
    
    # Execute evaluation
    contract.evaluate_submission(
        submission_text="The shadows stretched long across the floorboards. A soft scrape sounded from inside the locked closet, then the handle began to slowly turn.",
        target_emotion="suspenseful"
    )
    
    assert contract.get_total_records() == 1
    
    # Retrieve and parse record
    record_json = contract.get_record("0")
    record = json.loads(record_json)
    
    assert record["id"] == "0"
    assert record["submission_text"] == "The shadows stretched long across the floorboards. A soft scrape sounded from inside the locked closet, then the handle began to slowly turn."
    assert record["target_emotion"] == "suspenseful"
    assert record["verdict"] == "MATCH"
    assert record["confidence"] == 95
    assert record["literary_analysis"] == "The text effectively builds tension and fear using short, clipped sentences and eerie vocabulary, successfully Evoking suspense."
