Feature: Bone names match what FCollada stores
  The engine loader compares COLLADA node names after FCollada's CleanName,
  so the generated names must use the same rules.

  Scenario Outline: A node name is cleaned
    Given a DAE "rig.dae" with nodes:
      | name   | parent | type  |
      | Rig    |        | NODE  |
      | <name> | Rig    | JOINT |
    When I generate the skeletons
    Then the skeleton "Rig" has the bones "<bone>"

    Examples:
      | name  | bone  |
      | Leg.L | Leg_L |
      | 1-a.b | _-a_b |
      | Arm_R | Arm_R |
      | é     | _     |

  Scenario: A joint without a name takes its id
    Given a DAE "rig.dae" with nodes:
      | name | id      | parent | type  |
      | Rig  |         |        | NODE  |
      |      | Hip.001 | Rig    | JOINT |
    When I generate the skeletons
    Then the skeleton "Rig" has the bones "Hip_001"

  Scenario: An armature without a name takes its id for the file name and title
    Given a DAE "rig.dae" with nodes:
      | name | id         | parent     | type  |
      |      | fish_shoal |            | NODE  |
      | main |            | fish_shoal | JOINT |
    When I generate the skeletons
    Then no file is skipped
    And the output names it "fish_shoal" with the title "fish shoal" and the id "fish_shoal"
    And the skeleton "fish_shoal" has the identifier "main"
