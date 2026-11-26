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

  Scenario: A joint without a name gets an empty bone name
    Given a DAE "rig.dae" with nodes:
      | name | parent | type  |
      | Rig  |        | NODE  |
      |      | Rig    | JOINT |
    When I generate the skeletons
    Then the skeleton "Rig" has one bone with an empty name
