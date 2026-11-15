import QtQuick
import QtTest
import "../package/contents/ui" as Widget

TestCase {
    name: "PlasmoidTemplate"

    function test_counter_increments() {
        const component = Qt.createComponent("../package/contents/ui/CounterState.qml");
        compare(component.status, Component.Ready, component.errorString());
        const state = createTemporaryObject(component, this);
        compare(state.value, 0);
        state.increment();
        state.increment();
        compare(state.value, 2);
    }
}
