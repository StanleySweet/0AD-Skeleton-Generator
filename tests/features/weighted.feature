Feature: Export only the joints that deform the mesh

  Background:
    Given a DAE "rig.dae" with nodes:
      | name   | parent | type  |
      | Rig    |        | NODE  |
      | Root   | Rig    | JOINT |
      | Spine  | Root   | JOINT |
      | Head   | Spine  | JOINT |
      | Unused | Root   | JOINT |
      | Tip    | Unused | JOINT |

  Scenario: Every joint is exported by default
    Given the DAE "rig.dae" has a skin with weights:
      | joint | weight |
      | Head  | 1      |
    When I generate the skeletons
    Then the skeleton "Rig" has the bones "Root,Spine,Head,Unused,Tip"

  Scenario: Weighted joints and their parents are kept
    Given the DAE "rig.dae" has a skin with weights:
      | joint | weight |
      | Head  | 0.5    |
    When I generate the skeletons with --weighted-only
    Then the skeleton "Rig" has the bones "Root,Spine,Head"

  Scenario: Joints are matched by id as well as by sid
    Given the DAE "rig.dae" has a skin with weights:
      | joint     | weight |
      | id:Head   | 1      |
    When I generate the skeletons with --weighted-only
    Then the skeleton "Rig" has the bones "Root,Spine,Head"

  Scenario: Zero weights and the bind shape do not count
    Given the DAE "rig.dae" has a skin with weights:
      | joint | weight |
      | Head  | 0      |
      | bind  | 1      |
      | Tip   | 1      |
    When I generate the skeletons with --weighted-only
    Then the skeleton "Rig" has the bones "Root,Unused,Tip"

  Scenario: Several skins are merged
    Given the DAE "rig.dae" has a skin with weights:
      | joint | weight |
      | Head  | 1      |
    And the DAE "rig.dae" has a skin with weights:
      | joint | weight |
      | Tip   | 1      |
    When I generate the skeletons with --weighted-only
    Then the skeleton "Rig" has the bones "Root,Spine,Head,Unused,Tip"

  Scenario: Without a skin everything is exported
    When I generate the skeletons with --weighted-only
    Then the skeleton "Rig" has the bones "Root,Spine,Head,Unused,Tip"

  Scenario: Joints that carry a prop point are kept
    Given a DAE "rig.dae" with nodes:
      | name        | parent | type  |
      | Rig         |        | NODE  |
      | Root        | Rig    | JOINT |
      | Head        | Root   | JOINT |
      | Hand        | Root   | JOINT |
      | prop-weapon | Hand   | NODE  |
      | Foot        | Root   | JOINT |
      | prop_foot   | Foot   | NODE  |
      | Unused      | Root   | JOINT |
    And the DAE "rig.dae" has a skin with weights:
      | joint | weight |
      | Head  | 1      |
    When I generate the skeletons with --weighted-only
    Then the skeleton "Rig" has the bones "Root,Head,Hand,Foot"
