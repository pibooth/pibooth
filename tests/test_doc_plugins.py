# -*- coding: utf-8 -*-

"""Checks of the plugins given as examples in the documentation."""

import glob
import os.path as osp

import pytest
import pygame
from PIL import Image
from pibooth.utils import load_module
from pibooth.view import get_scene
from pibooth.view.pygame.window import PygameWindow

PLUGINS_DIR = osp.join(osp.dirname(osp.dirname(osp.abspath(__file__))), 'docs', 'sources', 'plugins')


@pytest.fixture
def window(init_lang, init_pygame):
    window = PygameWindow("Test", (800, 480))
    window.type = 'pygame'
    for name in ('wait', 'print'):
        scene = get_scene('pygame', name)
        scene.name = name
        window.add_scene(scene)
    yield window
    pygame.display.set_mode((400, 400), pygame.RESIZABLE)  # Shared with the other tests


@pytest.mark.parametrize('path', sorted(glob.glob(osp.join(PLUGINS_DIR, 'pibooth_*.py'))), ids=osp.basename)
def test_plugin_is_accepted(pm, path):
    plugin = load_module(path)
    assert plugin
    pm.register(plugin)  # Raise an exception if a hook is unknown
    assert pm.is_registered(plugin)


def test_logo(cfg, window, tmpdir):
    logo = str(tmpdir.join('logo.png'))
    Image.new('RGB', (50, 50), (10, 200, 30)).save(logo)
    plugin = load_module(osp.join(PLUGINS_DIR, 'pibooth_logo.py'))
    plugin.SPRITES.clear()
    plugin.pibooth_configure(cfg)
    cfg.set('LOGO', 'image', logo)

    for name, hook in (('wait', plugin.state_wait_enter), ('print', plugin.state_print_enter)):
        for _ in range(2):  # Entering again shall not add a second sprite
            window.set_scene(name)
            hook(cfg, window)
        window.draw()
        assert window.surface.get_at((800 - 20 - 48, 20 + 48))[:3] == (10, 200, 30)  # Not repainted
        assert [getattr(sprite, 'path', None) for sprite in window.scene.sprites].count(logo) == 1

    # The logo follows the size of the window
    window.set_scene('wait')
    window.surface = pygame.display.set_mode((600, 400), pygame.RESIZABLE)
    window.resize((600, 400))
    plugin.state_wait_do(cfg, window)
    window.draw()
    assert window.surface.get_at((600 - 20 - 40, 20 + 40))[:3] == (10, 200, 30)


@pytest.mark.parametrize('image', [False, True])
def test_getready_text(window, fond_path, monkeypatch, image):
    plugin = load_module(osp.join(PLUGINS_DIR, 'pibooth_getready_text.py'))
    monkeypatch.setattr(plugin.time, 'sleep', lambda seconds: None)
    window.bg_color_or_path = fond_path if image else (1, 2, 3)
    window.set_scene('wait')
    plugin.state_wait_exit(window)
    if not image:
        assert window.surface.get_at((0, 0))[:3] == (1, 2, 3)
