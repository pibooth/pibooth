"""Plugin to display a logo on the 'wait' and 'print' screens."""

import pibooth
from pibooth import pictures
from pibooth.view.pygame.sprites import BasePygameScene, ImageSprite

__version__ = "1.0.0"

SPRITES = {}  # One sprite per scene: {scene name: sprite}


def update_logo(cfg, win):
    """Create the sprite of the current scene if necessary, and place it."""
    if win.type != 'pygame':
        return  # Nothing to draw with the --nogui option

    if win.scene.name not in SPRITES:
        # - LAYER_STATUS: above the final picture, and not repainted with the text color
        # - outlines=False: no red rectangle in debug mode
        SPRITES[win.scene.name] = ImageSprite(win.scene, cfg.getpath('LOGO', 'image'), outlines=False,
                                              layer=BasePygameScene.LAYER_STATUS)

    # Nothing is drawn again if the position and the size are unchanged
    win_rect = win.get_rect()
    size = win_rect.height // 5
    SPRITES[win.scene.name].set_rect(win_rect.right - size - 20, 20, size, size)


@pibooth.hookimpl
def pibooth_configure(cfg):
    cfg.add_option('LOGO', 'image', pictures.get_filename('capture.png'),
                   "Path to the logo image")


@pibooth.hookimpl
def state_wait_enter(cfg, win):
    update_logo(cfg, win)


@pibooth.hookimpl
def state_wait_do(cfg, win):
    update_logo(cfg, win)  # The window may have been resized


@pibooth.hookimpl
def state_print_enter(cfg, win):
    update_logo(cfg, win)
