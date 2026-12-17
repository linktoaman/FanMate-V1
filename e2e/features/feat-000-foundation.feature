Feature: FEAT-000 Foundation
  FanMate serves a complete fictional event and reports whether its public deployment is ready.

  @FEAT-000 @FAC-001
  Scenario: Read the complete Northbank match scenario
    Given the service starts with the published Northbank fixture
    When the public scenario is requested
    Then the request succeeds with status 200 and contract version 1
    And the response contains the complete fictional match between Harbor FC and Summit City at Northbank Stadium
    And the response includes Morgan Lee's location and all three meeting landmarks
    And the response includes all three seat assignments and links the proposed swap to the other attendee's seat
    And the found navy knit scarf links to the loss report and the mock pickup links to that found scarf
    And both scarf verification details and the mock pickup instructions are present

  @FEAT-000 @FAC-002
  Scenario: Keep the public response generic when the fixture is missing
    Given the service starts without the Northbank fixture
    When the public scenario is requested
    Then the response has status 503 and says only "Scenario unavailable"
    And no scenario records or diagnostic details are returned

  @FEAT-000 @FAC-002
  Scenario: Keep the public response generic when the fixture is invalid
    Given the service starts with an invalid Northbank fixture
    When the public scenario is requested
    Then the response has status 503 and says only "Scenario unavailable"
    And no scenario records or diagnostic details are returned

  @FEAT-000 @FAC-003
  Scenario: Read the installed frontend and its assets
    Given the service has the complete installed frontend package
    When the public home page is requested
    Then the installed entry is returned with status 200
    When the entry script, its imported script, and the entry stylesheet are requested
    Then each installed asset is returned with status 200

  @FEAT-000 @FAC-003
  Scenario: Unknown frontend assets and API routes do not serve the home page
    Given the service has the complete installed frontend package
    When an unknown frontend asset and an unknown public API route are requested
    Then both responses have status 404 instead of returning the installed entry

  @FEAT-000 @FAC-004
  Scenario: Report ready with both deployment artifacts installed
    Given the service starts with the complete frontend package and the published Northbank fixture
    When deployment readiness is requested
    Then the response has status 200 and reports "ready"

  @FEAT-000 @FAC-004
  Scenario: Report unavailable when the frontend entry is missing
    Given the published Northbank fixture is valid and only the frontend entry is missing from the package
    When deployment readiness is requested
    Then the response has status 503 and reports "unavailable"

  @FEAT-000 @FAC-004
  Scenario: Report unavailable when the entry script is missing
    Given the published Northbank fixture is valid and only the entry script is missing from the package
    When deployment readiness is requested
    Then the response has status 503 and reports "unavailable"

  @FEAT-000 @FAC-004
  Scenario: Report unavailable when the entry stylesheet is missing
    Given the published Northbank fixture is valid and only the entry stylesheet is missing from the package
    When deployment readiness is requested
    Then the response has status 503 and reports "unavailable"

  @FEAT-000 @FAC-004
  Scenario: Report unavailable when an indirectly referenced asset is missing
    Given the published Northbank fixture is valid and only the script imported by the entry script is missing from the package
    When deployment readiness is requested
    Then the response has status 503 and reports "unavailable"

  @FEAT-000 @FAC-004
  Scenario: Report unavailable when the build manifest is missing
    Given the published Northbank fixture is valid and only the build manifest is missing from the package
    When deployment readiness is requested
    Then the response has status 503 and reports "unavailable"

  @FEAT-000 @FAC-004
  Scenario: Report unavailable when the scenario fixture is missing
    Given the complete frontend package is installed and the service starts without the Northbank fixture
    When deployment readiness is requested
    Then the response has status 503 and reports "unavailable"

  @FEAT-000 @FAC-004
  Scenario: Report unavailable when the scenario fixture is invalid
    Given the complete frontend package is installed and the service starts with an invalid Northbank fixture
    When deployment readiness is requested
    Then the response has status 503 and reports "unavailable"

  @FEAT-000 @FAC-004
  Scenario: Report preview health without deployment artifacts
    Given the preview API is running without a packaged frontend or a scenario fixture
    When preview health is requested
    Then the response has status 200 and reports "ok"
