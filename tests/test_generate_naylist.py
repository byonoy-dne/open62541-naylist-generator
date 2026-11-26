"""Unit tests on small synthetic nodesets: python3 -m unittest discover -s tests"""

import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import generate_naylist as g  # noqa: E402

HEADER = '<?xml version="1.0" encoding="utf-8"?>\n<UANodeSet xmlns="http://opcfoundation.org/UA/2011/03/UANodeSet.xsd">\n'

# A tiny namespace zero: reference type hierarchy, BaseObjectType, a folder, an object type
# with a mandatory, an optional and a placeholder child, a server object with a component and
# a method with arguments, and a data type with an encoding.
NS0 = HEADER + textwrap.dedent(
    """\
  <Aliases>
    <Alias Alias="HasSubtype">i=45</Alias>
    <Alias Alias="HasComponent">i=47</Alias>
    <Alias Alias="HasProperty">i=46</Alias>
    <Alias Alias="HasTypeDefinition">i=40</Alias>
    <Alias Alias="HasModellingRule">i=37</Alias>
    <Alias Alias="HasEncoding">i=38</Alias>
    <Alias Alias="Organizes">i=35</Alias>
  </Aliases>
  <UAReferenceType NodeId="i=31" BrowseName="References"/>
  <UAReferenceType NodeId="i=33" BrowseName="HierarchicalReferences">
    <References><Reference ReferenceType="HasSubtype" IsForward="false">i=31</Reference></References>
  </UAReferenceType>
  <UAReferenceType NodeId="i=32" BrowseName="NonHierarchicalReferences">
    <References><Reference ReferenceType="HasSubtype" IsForward="false">i=31</Reference></References>
  </UAReferenceType>
  <UAReferenceType NodeId="i=34" BrowseName="HasChild">
    <References><Reference ReferenceType="HasSubtype" IsForward="false">i=33</Reference></References>
  </UAReferenceType>
  <UAReferenceType NodeId="i=35" BrowseName="Organizes">
    <References><Reference ReferenceType="HasSubtype" IsForward="false">i=33</Reference></References>
  </UAReferenceType>
  <UAReferenceType NodeId="i=44" BrowseName="Aggregates">
    <References><Reference ReferenceType="HasSubtype" IsForward="false">i=34</Reference></References>
  </UAReferenceType>
  <UAReferenceType NodeId="i=45" BrowseName="HasSubtype">
    <References><Reference ReferenceType="HasSubtype" IsForward="false">i=34</Reference></References>
  </UAReferenceType>
  <UAReferenceType NodeId="i=46" BrowseName="HasProperty">
    <References><Reference ReferenceType="HasSubtype" IsForward="false">i=44</Reference></References>
  </UAReferenceType>
  <UAReferenceType NodeId="i=47" BrowseName="HasComponent">
    <References><Reference ReferenceType="HasSubtype" IsForward="false">i=44</Reference></References>
  </UAReferenceType>
  <UAReferenceType NodeId="i=40" BrowseName="HasTypeDefinition">
    <References><Reference ReferenceType="HasSubtype" IsForward="false">i=32</Reference></References>
  </UAReferenceType>
  <UAReferenceType NodeId="i=37" BrowseName="HasModellingRule">
    <References><Reference ReferenceType="HasSubtype" IsForward="false">i=32</Reference></References>
  </UAReferenceType>
  <UAReferenceType NodeId="i=38" BrowseName="HasEncoding">
    <References><Reference ReferenceType="HasSubtype" IsForward="false">i=32</Reference></References>
  </UAReferenceType>
  <UAReferenceType NodeId="i=999" BrowseName="UnusedReference">
    <References><Reference ReferenceType="HasSubtype" IsForward="false">i=32</Reference></References>
  </UAReferenceType>
  <UAObject NodeId="i=78" BrowseName="Mandatory"/>
  <UAObject NodeId="i=80" BrowseName="Optional"/>
  <UAObject NodeId="i=11508" BrowseName="OptionalPlaceholder"/>
  <UAObjectType NodeId="i=58" BrowseName="BaseObjectType"/>
  <UAObjectType NodeId="i=61" BrowseName="FolderType">
    <References><Reference ReferenceType="HasSubtype" IsForward="false">i=58</Reference></References>
  </UAObjectType>
  <UAObject NodeId="i=84" BrowseName="Root">
    <References><Reference ReferenceType="HasTypeDefinition">i=61</Reference></References>
  </UAObject>
  <UAObject NodeId="i=85" BrowseName="Objects" ParentNodeId="i=84">
    <References>
      <Reference ReferenceType="Organizes" IsForward="false">i=84</Reference>
      <Reference ReferenceType="HasTypeDefinition">i=61</Reference>
    </References>
  </UAObject>
  <UAObjectType NodeId="i=1000" BrowseName="WidgetType">
    <References>
      <Reference ReferenceType="HasSubtype" IsForward="false">i=58</Reference>
      <Reference ReferenceType="HasComponent">i=1001</Reference>
      <Reference ReferenceType="HasComponent">i=1002</Reference>
      <Reference ReferenceType="HasComponent">i=1003</Reference>
    </References>
  </UAObjectType>
  <UAObject NodeId="i=1001" BrowseName="Must" ParentNodeId="i=1000">
    <References>
      <Reference ReferenceType="HasTypeDefinition">i=58</Reference>
      <Reference ReferenceType="HasModellingRule">i=78</Reference>
    </References>
  </UAObject>
  <UAObject NodeId="i=1002" BrowseName="Maybe" ParentNodeId="i=1000">
    <References>
      <Reference ReferenceType="HasTypeDefinition">i=58</Reference>
      <Reference ReferenceType="HasModellingRule">i=80</Reference>
    </References>
  </UAObject>
  <UAObject NodeId="i=1003" BrowseName="Slot" ParentNodeId="i=1000">
    <References>
      <Reference ReferenceType="HasTypeDefinition">i=58</Reference>
      <Reference ReferenceType="HasModellingRule">i=11508</Reference>
    </References>
  </UAObject>
  <UAObjectType NodeId="i=1100" BrowseName="UnusedType">
    <References><Reference ReferenceType="HasSubtype" IsForward="false">i=58</Reference></References>
  </UAObjectType>
  <UAObject NodeId="i=2253" BrowseName="Server" ParentNodeId="i=85">
    <References>
      <Reference ReferenceType="Organizes" IsForward="false">i=85</Reference>
      <Reference ReferenceType="HasTypeDefinition">i=58</Reference>
      <Reference ReferenceType="HasComponent">i=2300</Reference>
      <Reference ReferenceType="HasComponent">i=2400</Reference>
    </References>
  </UAObject>
  <UAObject NodeId="i=2300" BrowseName="Feature" ParentNodeId="i=2253">
    <References><Reference ReferenceType="HasTypeDefinition">i=58</Reference></References>
  </UAObject>
  <UAMethod NodeId="i=2400" BrowseName="DoIt" ParentNodeId="i=2253">
    <References><Reference ReferenceType="HasProperty">i=2401</Reference></References>
  </UAMethod>
  <UAVariable NodeId="i=2401" BrowseName="InputArguments" ParentNodeId="i=2400" DataType="i=296"/>
  <UADataType NodeId="i=22" BrowseName="Structure"/>
  <UADataType NodeId="i=296" BrowseName="Argument">
    <References>
      <Reference ReferenceType="HasSubtype" IsForward="false">i=22</Reference>
      <Reference ReferenceType="HasEncoding">i=298</Reference>
    </References>
  </UADataType>
  <UAObject NodeId="i=298" BrowseName="Default Binary"/>
</UANodeSet>
"""
)

# An application nodeset: one widget under Objects, defining its own namespace.
APP = HEADER + textwrap.dedent(
    """\
  <NamespaceUris><Uri>urn:test:app</Uri></NamespaceUris>
  <UAObject NodeId="ns=1;i=1" BrowseName="1:MyWidget" ParentNodeId="i=85">
    <References>
      <Reference ReferenceType="i=35" IsForward="false">i=85</Reference>
      <Reference ReferenceType="i=40">i=1000</Reference>
    </References>
  </UAObject>
</UANodeSet>
"""
)


class GeneratorTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        base = Path(self.dir.name)
        self.ns0 = base / "ns0.xml"
        self.ns0.write_text(NS0, encoding="utf-8")
        self.app = base / "app.xml"
        self.app.write_text(APP, encoding="utf-8")
        self.out = base / "nay.txt"
        self.base = base

    def tearDown(self):
        self.dir.cleanup()

    def run_tool(self, *extra):
        code = g.main([str(self.app), "-d", str(self.ns0), "-o", str(self.out), *extra])
        listed = set(self.out.read_text().split()) if code == 0 else None
        return code, listed

    def test_type_and_mandatory_children_kept(self):
        code, listed = self.run_tool()
        self.assertEqual(code, 0)
        for kept in (
            "i=1000",
            "i=1001",
            "i=1003",
            "i=58",
            "i=85",
            "i=84",
            "i=78",
            "i=11508",
        ):
            self.assertNotIn(kept, listed)
        self.assertIn("i=1100", listed)

    def test_optional_kept_by_default_pruned_on_request(self):
        _, listed = self.run_tool()
        self.assertNotIn("i=1002", listed)
        _, listed = self.run_tool("--prune-optional")
        self.assertIn("i=1002", listed)
        self.assertNotIn("i=1001", listed)

    def test_keep_file_rescues_optional_child(self):
        keep = self.base / "keep.txt"
        keep.write_text("i=1002  # the firmware instantiates it\n", encoding="utf-8")
        _, listed = self.run_tool("--prune-optional", "-k", str(keep))
        self.assertNotIn("i=1002", listed)

    def test_plain_instance_keeps_properties_not_components(self):
        keep = self.base / "keep.txt"
        keep.write_text("i=2400\n", encoding="utf-8")
        _, listed = self.run_tool("-k", str(keep))
        self.assertNotIn("i=2400", listed)
        self.assertNotIn("i=2401", listed)
        self.assertNotIn("i=2253", listed)  # parent of a kept node
        self.assertNotIn("i=296", listed)  # data type of the argument variable
        self.assertIn("i=2300", listed)  # a component of the server, nobody needs it

    def test_encodings_only_on_request(self):
        keep = self.base / "keep.txt"
        keep.write_text("i=296\n", encoding="utf-8")
        _, listed = self.run_tool("-k", str(keep))
        self.assertIn("i=298", listed)
        _, listed = self.run_tool("-k", str(keep), "--encodings")
        self.assertNotIn("i=298", listed)

    def test_all_refs_keeps_unused_reference_types(self):
        _, listed = self.run_tool()
        self.assertIn("i=999", listed)
        _, listed = self.run_tool("--all-refs")
        self.assertNotIn("i=999", listed)

    def test_keep_file_rejects_unknown_nodes_and_index_namespaces(self):
        keep = self.base / "keep.txt"
        keep.write_text("i=4242\n", encoding="utf-8")
        self.assertEqual(self.run_tool("-k", str(keep))[0], 2)
        keep.write_text("ns=1;i=1\n", encoding="utf-8")
        with self.assertRaises(ValueError):
            self.run_tool("-k", str(keep))

    def test_server_seeds_respect_feature_switches(self):
        src = self.base / "o62" / "src" / "server"
        src.mkdir(parents=True)
        (self.base / "o62" / "plugins").mkdir()
        schema = self.base / "o62" / "tools" / "schema"
        schema.mkdir(parents=True)
        (self.base / "o62" / "CMakeLists.txt").write_text(
            'option(UA_ENABLE_DEFAULT_OFF "x" OFF)\n', encoding="utf-8"
        )
        (schema / "NodeIds.csv").write_text(
            "Server,2253,Object\nServer_Feature,2300,Object\n"
            "Server_DoIt,2400,Method\nUnusedType,1100,ObjectType\n",
            encoding="utf-8",
        )
        (src / "ns0.c").write_text(
            textwrap.dedent(
                """\
            use(UA_NS0ID(SERVER_DOIT));
            #ifdef UA_ENABLE_FEATURE
            use(UA_NS0ID_SERVER_FEATURE);
            #else
            UA_Server_deleteNode(server, UA_NODEID_NUMERIC(0, UA_NS0ID_SERVER_FEATURE), true);
            #endif
            #ifdef UA_ENABLE_DEFAULT_OFF
            use(UA_NS0ID_UNUSEDTYPE);
            #endif
            """
            ),
            encoding="utf-8",
        )
        o62 = str(self.base / "o62")
        _, listed = self.run_tool("--open62541", o62, "-D", "UA_ENABLE_FEATURE=OFF")
        self.assertNotIn("i=2400", listed)
        self.assertIn("i=2300", listed)
        _, listed = self.run_tool("--open62541", o62, "-D", "UA_ENABLE_FEATURE=ON")
        self.assertNotIn("i=2300", listed)
        _, listed = self.run_tool("--open62541", o62)  # not declared: counts as on
        self.assertNotIn("i=2300", listed)
        _, listed = self.run_tool("--open62541", o62, "-D", "UA_ENABLE_FEATURE=OFF")
        self.assertIn("i=1100", listed)  # declared OFF by default, not passed
        _, listed = self.run_tool(
            "--open62541",
            o62,
            "-D",
            "UA_ENABLE_FEATURE=OFF",
            "-D",
            "UA_ENABLE_DEFAULT_OFF=ON",
        )
        self.assertNotIn("i=1100", listed)
        not_seeds = self.base / "not_seeds.txt"
        not_seeds.write_text("i=2400\n", encoding="utf-8")
        _, listed = self.run_tool(
            "--open62541", o62, "-D", "UA_ENABLE_FEATURE=OFF", "--not-seeds", str(not_seeds)
        )
        self.assertIn("i=2400", listed)

    def test_condition_values(self):
        d = {"UA_ENABLE_A": True, "UA_ENABLE_B": False}
        self.assertTrue(
            g.condition_value("defined(UA_ENABLE_A) && !defined(UA_ENABLE_B)", d)
        )
        self.assertFalse(g.condition_value("defined(UA_ENABLE_B)", d))
        self.assertIsNone(g.condition_value("defined(UA_ENABLE_C)", d))
        self.assertFalse(
            g.condition_value("defined(UA_ENABLE_B) && defined(UA_ENABLE_C)", d)
        )
        self.assertTrue(
            g.condition_value("defined(UA_ENABLE_A) || defined(UA_ENABLE_C)", d)
        )
        self.assertIsNone(g.condition_value("UA_MULTITHREADING >= 100", d))

    def test_output_unchanged_file_not_rewritten(self):
        self.run_tool()
        stamp = self.out.stat().st_mtime_ns
        self.run_tool()
        self.assertEqual(stamp, self.out.stat().st_mtime_ns)


if __name__ == "__main__":
    unittest.main()
