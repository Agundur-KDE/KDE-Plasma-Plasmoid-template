import QtQuick
import QtTest

TestCase {
    name: "ProductionConfig"
    when: windowShown
    width: 500
    height: 300
    visible: true

    function test_greeting_edits_flow_to_config_alias() {
        const component = Qt.createComponent("../package/contents/ui/configGeneral.qml");
        compare(component.status, Component.Ready, component.errorString());
        const page = createTemporaryObject(component, this, {width: 480, height: 280});
        verify(page !== null);
        const field = findChild(page, "greetingField");
        verify(field !== null);
        page.cfg_Greeting = "Hello";
        compare(field.text, "Hello");
        field.text = "Changed";
        compare(page.cfg_Greeting, "Changed");
    }
}
