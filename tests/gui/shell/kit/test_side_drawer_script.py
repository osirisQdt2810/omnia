"""The side drawer (gui/shell/kit/web/side-drawer.js), run in node on the fake DOM: the
window's resize is listened to only while the drawer is open."""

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
