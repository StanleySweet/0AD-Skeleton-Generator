Feature: Command line

  Background:
    Given a DAE "rig.dae" with nodes:
      | name | parent | type  |
      | Rig  |        | NODE  |
      | Root | Rig    | JOINT |
      | Leaf | Root   | JOINT |

  Scenario: Generate from the given folders
    When I run the script with "--input INPUT --output OUTPUT"
    Then the exit code is 0
    And the output contains "Done generating file: "
    And the output folder has the files "Rig.xml"

  Scenario: A skipped file gives exit code 1
    Given a file "broken.dae" containing "not xml"
    When I run the script with "--input INPUT --output OUTPUT"
    Then the exit code is 1
    And the error output contains "Skipping broken.dae"

  Scenario: Weighted only on the command line
    Given the DAE "rig.dae" has a skin with weights:
      | joint | weight |
      | Root  | 1      |
    When I run the script with "--input INPUT --output OUTPUT --weighted-only"
    Then the exit code is 0
    And the skeleton "Rig" has the bones "Root"
