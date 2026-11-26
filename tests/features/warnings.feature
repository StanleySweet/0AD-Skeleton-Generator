Feature: Warn about mesh problems the engine validator reports

  Background:
    Given a DAE "rig.dae" with nodes:
      | name | parent | type  |
      | Rig  |        | NODE  |
      | Root | Rig    | JOINT |

  Scenario: A clean rig gives no warning
    Given the DAE "rig.dae" has a skin with weights:
      | joint | weight |
      | Root  | 1      |
    When I generate the skeletons
    Then the error output is empty

  Scenario: A morph controller is reported but the file is still generated
    Given the DAE "rig.dae" has a morph controller "morph1"
    When I generate the skeletons
    Then no file is skipped
    And the error output contains "Warning: rig.dae: controller 'morph1' contains an invalid controller <morph>, only <skin> is supported"
    And the output folder has the files "Rig.xml"

  Scenario: Vertices without weight are reported
    Given the DAE "rig.dae" has a skin with weights:
      | joint | weight |
      | Root  | 1      |
      | none  |        |
      | none  |        |
    When I generate the skeletons
    Then the error output contains "controller 'skin1' has 2 (out of 3) vertices with no weight and no bone assigned."
    And the error output contains "Use P294 to find them in Blender."
    And the output folder has the files "Rig.xml"

  Scenario: A controller with only a skin, asset and extra is fine
    Given the DAE "rig.dae" has a skin with weights:
      | joint | weight |
      | Root  | 1      |
    And the DAE "rig.dae" has an asset and an extra in its controller
    When I generate the skeletons
    Then the error output is empty

  Scenario: A skin without vcount text has no vertices to report
    Given the DAE "rig.dae" has a controller with an empty vcount
    When I generate the skeletons
    Then the error output is empty
