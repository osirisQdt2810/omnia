"""The side drawer (gui/shell/kit/web/side-drawer.js), run in node on the fake DOM: the
window's resize is listened to only while the drawer is open, and one is open at a time.
"""

from __future__ import annotations

from omnia.gui.shell.kit.assets import side_drawer

_PAGE = """
function resizers() {
  return windowListeners.filter(function (l) { return l.type === 'resize'; }).length;
}
const drawer = omniaSideDrawer('omnia-test-drawer', {width: 320, labels: {}});
"""


def _run(run_in_page, *steps: str) -> list:
    return run_in_page(side_drawer()[1], _PAGE, *steps)


class TestTheResizeListener:
    def test_it_is_added_on_open_and_removed_on_close(self, run_in_page):
        (counts,) = _run(
            run_in_page,
            "const counts = [resizers()];"
            "drawer.open(); counts.push(resizers());"
            "drawer.close(); counts.push(resizers());"
            "drawer.open(); counts.push(resizers());"
            "out.push(counts);",
        )
        assert counts == [0, 1, 0, 1]

    def test_remove_lets_go_of_it(self, run_in_page):
        (count,) = _run(
            run_in_page,
            "drawer.open(); drawer.remove(); out.push(resizers());",
        )
        assert count == 0

    def test_an_open_drawer_follows_the_window(self, run_in_page):
        (width,) = _run(
            run_in_page,
            "drawer.configure({width: 700, labels: {}}); drawer.open();"
            "window.innerWidth = 600; fireWindow('resize');"
            "out.push(document.documentElement.style['--omnia-drawer-w']);",
        )
        assert width == "450px"


class TestTwoDrawers:
    _OTHER = """
let closed = 0;
const root = document.documentElement;
const other = omniaSideDrawer('omnia-other', {
  width: 500, labels: {}, onClose: function () { closed += 1; other.close(); },
});
function look() {
  return [
    other.element.classList.contains('omnia-drawer--open'),
    drawer.element.classList.contains('omnia-drawer--open'),
    root.classList.contains('omnia-drawer-open'),
    root.style['--omnia-drawer-w'],
    closed,
  ];
}
"""

    def test_opening_one_closes_the_other_and_tells_its_owner(self, run_in_page):
        (state,) = _run(
            run_in_page, self._OTHER, "other.open(); drawer.open(); out.push(look());"
        )
        assert state == [False, True, True, "320px", 1]

    def test_closing_or_removing_the_closed_one_leaves_the_page_its_room(
        self, run_in_page
    ):
        state, listening = _run(
            run_in_page,
            self._OTHER,
            "other.open(); drawer.open(); other.close(); other.remove();"
            "out.push(look()); out.push(resizers());",
        )
        assert state == [False, True, True, "320px", 1]
        assert listening == 1

    def test_configuring_a_closed_one_leaves_the_open_ones_width(self, run_in_page):
        (state,) = _run(
            run_in_page,
            self._OTHER,
            "drawer.open(); other.configure({width: 700, labels: {}});"
            "out.push(look());",
        )
        assert state[3] == "320px"

    def test_opening_an_open_one_again_tells_nobody(self, run_in_page):
        (state,) = _run(
            run_in_page, self._OTHER, "other.open(); other.open(); out.push(look());"
        )
        assert state == [True, False, True, "500px", 0]
