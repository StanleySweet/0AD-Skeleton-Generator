Feature: Generate a skeleton file from a DAE rig

  Scenario: A single root bone is the identifier
    Given a DAE "rig.dae" with nodes:
      | name   | parent | type  |
      | Rig    |        | NODE  |
      | Root   | Rig    | JOINT |
      | Spine  | Root   | JOINT |
      | Head   | Spine  | JOINT |
      | ArmL   | Spine  | JOINT |
    When I generate the skeletons
    Then no file is skipped
    And the skeleton "Rig" has the bones "Root,Spine,Head,ArmL"
    And the skeleton "Rig" has the identifier "Root"
    And the skeleton "Rig" maps the bones "Root,Spine,Head,ArmL"
    And the output names it "Rig" with the title "Rig" and the id "Rig"

  Scenario: Several root bones use the armature as identifier
    Given a DAE "rig.dae" with nodes:
      | name | parent | type  |
      | Rig  |        | NODE  |
      | A    | Rig    | JOINT |
      | B    | Rig    | JOINT |
    When I generate the skeletons
    Then the skeleton "Rig" has the identifier "Rig"
    And the skeleton "Rig" has the bones "A,B"

  Scenario: Underscores and spaces in the armature name
    Given a DAE "rig.dae" with nodes:
      | name      | parent    | type  |
      | My_Rig 2  |           | NODE  |
      | Root      | My_Rig 2  | JOINT |
    When I generate the skeletons
    Then the output names it "My_Rig 2" with the title "My Rig 2" and the id "My_Rig_2"

  Scenario: Joints below a nested node are found
    Given a DAE "rig.dae" with nodes:
      | name  | parent | type  |
      | Rig   |        | NODE  |
      | Group | Rig    | NODE  |
      | Root  | Group  | JOINT |
    When I generate the skeletons
    Then the skeleton "Group" has the bones "Root"

  Scenario: Joints at the top of the scene are kept and named after the file
    Given a DAE "walk.dae" with nodes:
      | name | parent | type  |
      | Root |        | JOINT |
      | Leaf | Root   | JOINT |
    When I generate the skeletons
    Then the skeleton "walk" has the bones "Root,Leaf"
    And the skeleton "walk" has the identifier "Root"

  Scenario: Several top-level root joints cannot be identified
    Given a DAE "rig.dae" with nodes:
      | name | parent | type  |
      | A    |        | JOINT |
      | B    |        | JOINT |
    When I generate the skeletons
    Then the file "rig.dae" is skipped with "several root joints without a parent node"

  Scenario: Prop points are not bones
    Given a DAE "rig.dae" with nodes:
      | name      | parent | type  |
      | Rig       |        | NODE  |
      | Root      | Rig    | JOINT |
      | prop-hand | Root   | JOINT |
      | prop_head | Root   | JOINT |
      | property  | Root   | JOINT |
      | Mesh      | Root   | NODE  |
    When I generate the skeletons
    Then the skeleton "Rig" has the bones "Root,property"

  Scenario: Two armatures with different joints in one file
    Given a DAE "rig.dae" with nodes:
      | name | parent | type  |
      | R1   |        | NODE  |
      | A    | R1     | JOINT |
      | R2   |        | NODE  |
      | B    | R2     | JOINT |
    When I generate the skeletons
    Then the file "rig.dae" is skipped with "more than one armature"

  Scenario: A copy of the same armature is used once
    Given a DAE "rig.dae" with nodes:
      | name | parent | type  |
      | Rig  |        | NODE  |
      | Root | Rig    | JOINT |
      | Leaf | Root   | JOINT |
    And the DAE "rig.dae" has a copy of the armature "Rig" named "RigCopy"
    When I generate the skeletons
    Then no file is skipped
    And the output folder has the files "Rig.xml"
    And the skeleton "Rig" has the bones "Root,Leaf"

  Scenario: No joints
    Given a DAE "rig.dae" with nodes:
      | name | parent | type |
      | Rig  |        | NODE |
    When I generate the skeletons
    Then the file "rig.dae" is skipped with "no joints found"

  Scenario: No visual scene
    Given a DAE "rig.dae" without a visual scene
    When I generate the skeletons
    Then the file "rig.dae" is skipped with "no <visual_scene>"

  Scenario: A file that is not XML
    Given a file "broken.dae" containing "not xml"
    When I generate the skeletons
    Then the file "broken.dae" is skipped with "syntax error"

  Scenario: Other files are ignored, the extension is case-insensitive
    Given a file "notes.txt" containing "hello"
    And a DAE "RIG.DAE" with nodes:
      | name | parent | type  |
      | Rig  |        | NODE  |
      | Root | Rig    | JOINT |
    When I generate the skeletons
    Then no file is skipped
    And the output folder has the files "Rig.xml"

  Scenario: Good files are written even when another one fails
    Given a file "a_broken.dae" containing "not xml"
    And a DAE "b_rig.dae" with nodes:
      | name | parent | type  |
      | Rig  |        | NODE  |
      | Root | Rig    | JOINT |
    When I generate the skeletons
    Then 1 file is skipped
    And the output folder has the files "Rig.xml"

  Scenario: The legacy function name still works
    Given a DAE "rig.dae" with nodes:
      | name | parent | type  |
      | Rig  |        | NODE  |
      | Root | Rig    | JOINT |
    When I generate the skeletons with the legacy name
    Then the output folder has the files "Rig.xml"

  Scenario: 191 bones are accepted
    Given a DAE "rig.dae" with a chain of 191 bones
    When I generate the skeletons
    Then no file is skipped

  Scenario: 192 bones are refused with a hint
    Given a DAE "rig.dae" with a chain of 192 bones
    When I generate the skeletons
    Then the file "rig.dae" is skipped with "too many bones 192/191, try --weighted-only"

  Scenario: 192 bones are refused without the hint when already weighted-only
    Given a DAE "rig.dae" with a chain of 192 bones
    And the DAE "rig.dae" has a skin with weights:
      | joint | weight |
      | b191  | 1      |
    When I generate the skeletons with --weighted-only
    Then the file "rig.dae" is skipped with "too many bones 192/191"
    And the error output does not contain "try --weighted-only"

  Scenario: A prop point next to the root bone is not a root
    Given a DAE "rig.dae" with nodes:
      | name      | parent | type  |
      | Rig       |        | NODE  |
      | Root      | Rig    | JOINT |
      | prop-hand | Rig    | JOINT |
    When I generate the skeletons
    Then the skeleton "Rig" has the bones "Root"
    And the skeleton "Rig" has the identifier "Root"
