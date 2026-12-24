.. _migrate_plugin:

Migrate a plugin from 2.x to 3
------------------------------

The hooks of ``pibooth`` 2.x all exist in ``pibooth`` 3, with the same names and the
same arguments. What changes is what a plugin can do inside them: the screen is made
of sprites, the camera runs in the background and the user actions are events.

Is my plugin concerned?
^^^^^^^^^^^^^^^^^^^^^^^

A plugin which only uses ``cfg``, ``app.previous_picture_file``, ``app.count``,
``app.leds`` or ``app.printer.is_ready()`` (upload of the pictures, lights, sounds, ...)
usually works without any change. Search these words in the code of the others:

.. list-table::
   :header-rows: 1
   :widths: 50 50

   * - Found in the plugin
     - Read
   * - ``win.surface``, ``win.show_...``, ``win.flash``
     - :ref:`migrate_display`
   * - ``app.find_..._event``, ``BUTTONDOWN``
     - :ref:`migrate_events`
   * - ``state_preview_do``, ``state_capture_do``, ``state_processing_do``, ``state_processing_enter``, ``app.capture_date``
     - :ref:`migrate_sequence`
   * - ``app.camera``, ``pibooth_setup_camera``
     - :ref:`migrate_camera`
   * - ``print_file``, ``pictures_per_page``
     - :ref:`migrate_printer`
   * - ``from pibooth... import ...``
     - :ref:`migrate_names`

.. _migrate_display:

Display something
^^^^^^^^^^^^^^^^^

In 2.x, a plugin draws on ``win.surface``. In 3, the window draws the sprites of the
current scene (``win.scene``) after the hooks have been called: what is drawn directly on the
surface is erased by the next full redraw, and may never be sent to the screen. **Add a sprite to the
scene instead**, ``pibooth`` then draws it when necessary.

Before:

.. code-block:: python

    @pibooth.hookimpl
    def state_wait_enter(app, win):
        win.surface.blit(app.logo, (20, 20))

    @pibooth.hookimpl
    def state_wait_do(app, win):
        win.surface.blit(app.logo, (20, 20))  # May have been erased

After:

.. literalinclude:: pibooth_logo.py
    :language: python

What to know about sprites:

- they are in ``pibooth.view.pygame.sprites``: ``ImageSprite`` (path, RGB color, PIL image
  or pygame surface) and ``TextSprite``
- create a sprite only **once** per scene, then update it with ``set_skin()``, ``set_text()``,
  ``set_rect()``, ``show()`` and ``hide()``
- a PIL image shall be in ``RGB`` or ``RGBA`` mode, use ``image.convert('RGB')`` if necessary
  (a QR code for instance)
- the images of the default layer (``LAYER_IMAGES``) are repainted with the color of the
  texts. Give ``colorize=False`` or an other layer to keep the original colors
- don't use ``LAYER_ARROWS``, it is reserved to the arrows
- set ``sprite.on_pressed`` to a function without argument to make a button of the sprite

The methods of the 2.x window are replaced by the ones of the scene. ``pibooth`` already
calls them, a plugin needs them only to change the standard behavior:

.. list-table::
   :header-rows: 1
   :widths: 50 50

   * - 2.x
     - 3
   * - ``win.show_intro(image)``, ``win.show_print(image)``, ``win.show_finished(image)``, ``win.show_image(image)``
     - ``win.scene.set_image(image)`` during the corresponding state
   * - ``win.show_choice(choices)``
     - ``win.scene.set_choices(choices)``
   * - ``win.show_choice(choices, selected)``
     - ``win.scene.set_selected_choice(selected)``
   * - ``win.show_oops()``, ``win.show_work_in_progress()``
     - nothing, the scene is displayed with its state
   * - ``win.set_capture_number(current, total)``
     - ``win.scene.set_capture_number(current, total)``
   * - ``win.set_print_number(number, failure)``
     - ``win.set_system_status(number, failure)``
   * - ``with win.flash(2):``
     - ``win.scene.set_flash(True)`` then ``False``
   * - ``win.bg_color``
     - ``win.bg_color_or_path``

To display a whole new screen, declare a state with its own scene in the
``pibooth_setup_states`` hook: see the custom state in the :doc:`examples`.

.. _migrate_events:

React to the user actions
^^^^^^^^^^^^^^^^^^^^^^^^^

The buttons, the keyboard and the touchscreen all generate the same events, defined in
``pibooth.evts``. The ``app.find_..._event`` methods no longer exist.

.. list-table::
   :header-rows: 1
   :widths: 50 50

   * - 2.x
     - 3
   * - ``app.find_capture_event(events)``
     - ``evts.find_event(events, evts.EVT_PIBOOTH_CAPTURE)``
   * - ``app.find_print_event(events)``
     - ``evts.find_event(events, evts.EVT_PIBOOTH_PRINT)``
   * - ``app.find_settings_event(events)``
     - ``win.is_menu_shown``, the hooks of the states are not called while the menu is displayed
   * - ``app.find_print_status_event(events)``
     - ``evts.find_event(events, evts.EVT_PIBOOTH_PRINTER_UPDATE)``
   * - ``app.find_choice_event(events)``
     - ``EVT_PIBOOTH_CAPTURE`` to choose the displayed layout, ``EVT_PIBOOTH_PRINT`` to show the next one
   * - ``pibooth.utils.get_event_pos``
     - ``pibooth.evts.get_event_pos``

A plugin which simulates a button (remote control, ...) posts the event, from any thread:

.. code-block:: python

    # 2.x
    pygame.event.post(pygame.event.Event(BUTTONDOWN, capture=1, printer=0,
                                         button=app.buttons.capture))
    # 3
    evts.post(evts.EVT_PIBOOTH_CAPTURE)

The keys have changed too: ``C`` takes a capture (``P`` in 2.x) and ``P`` prints
(``CTRL+E`` in 2.x).

.. _migrate_sequence:

Follow the sequence
^^^^^^^^^^^^^^^^^^^

In 2.x, the preview, the capture and the processing block the application: their ``do``
hook is called one time, and the work is finished when the hook of the plugin is called.
In 3 they run in the background, and **the** ``do`` **hooks are called in a loop** until the
work is finished.

- An action to do one time goes in the ``enter`` or the ``exit`` hook, not in ``do``.
- The final picture (``app.previous_picture`` and ``app.previous_picture_file``) is not
  available during the first calls of ``state_processing_do``. Use ``state_processing_exit``:

  .. code-block:: python

      @pibooth.hookimpl
      def state_processing_exit(app):
          upload(app.previous_picture_file)

- The captures are taken from the camera, and ``pibooth_setup_picture_factory`` is called,
  at the **beginning** of the ``processing`` state, before the ``state_processing_enter``
  hook of the plugins. What the factory hook needs shall be ready before: prepare it in
  ``state_capture_exit``, or in the factory hook itself. For the same reason, changing
  ``[GENERAL][directory]`` in ``state_processing_enter`` is too late for the current picture.
- ``app.capture_date`` is set when the first capture starts. It is still ``None`` during the
  first preview, where 2.x had already set it.

**Never block in a hook**: no ``time.sleep()`` and no long operation, else the screen and the
buttons are frozen. Use a :py:class:`pibooth.utils.PollingTimer` to wait, and an ``AsyncTask``
for a long operation:

.. code-block:: python

    import pygame
    from pibooth import evts
    from pibooth.tasks import AsyncTask
    from pibooth.utils import LOGGER

    EVT_UPLOADED = pygame.event.custom_type()

    @pibooth.hookimpl
    def state_processing_exit(app):
        AsyncTask(upload, (app.previous_picture_file,), event=EVT_UPLOADED)

    @pibooth.hookimpl
    def state_wait_do(events):  # Same thing in state_print_do and state_finish_do
        for event in events:
            if event.type == EVT_UPLOADED:
                if event.exception:
                    LOGGER.error("Upload failed: %s", event.exception)
                else:
                    LOGGER.info("Picture available at %s", event.result)

The task runs in a thread: it shall not touch the window or the sprites, do it in the hook
which receives the event. An event is only seen by the state active when it arrives, so
handle it in each state where it may happen. ``evts.find_event()`` raises the exception of
the task, which leads to the "Oops" screen: use it if the sequence can not go on after a
failure. Without ``event``, an exception raised by the task is silently lost.

.. _migrate_camera:

Drive the camera
^^^^^^^^^^^^^^^^

.. list-table::
   :header-rows: 1
   :widths: 50 50

   * - 2.x
     - 3
   * - ``app.camera.preview(win)``
     - ``app.camera.preview(rect)``, the frames are received with the event ``EVT_PIBOOTH_CAM_PREVIEW``
   * - ``app.camera.preview_countdown(5)``, ``app.camera.preview_wait(5)``
     - ``app.camera.set_overlay(text)`` at each change of the text
   * - ``app.camera.capture(effect)``
     - the same, but returns immediately: the end is notified by the event ``EVT_PIBOOTH_CAM_CAPTURE``
   * - ``app.camera.get_captures()``
     - ``app.camera.grab_captures()``

``grab_captures()`` empties the buffer as ``get_captures()`` did: a plugin calling it before
``pibooth`` removes the captures from the final picture.

A custom camera returned by ``pibooth_setup_camera`` implements three methods. The base
class manages the threads and the events:

.. list-table::
   :header-rows: 1
   :widths: 50 50

   * - 2.x
     - 3
   * - ``preview``, ``preview_countdown``, ``preview_wait``, ``_show_overlay``
     - ``get_preview_image()``: return one frame (PIL image), drawing ``self._overlay`` on it if defined
   * - ``capture(effect)``
     - ``get_capture_image(effect)``: take the capture, append it to ``self._captures`` and return the image
   * - ``_post_process_capture(data)``
     - ``_process_capture(data)``: return the PIL image from an element of ``self._captures``
   * - ``quit``
     - ``_specific_cleanup()``

The ``RpiCamera`` class (legacy ``picamera``) no longer exists, ``Rpi2Camera`` replaces it.

.. _migrate_printer:

Drive the printer
^^^^^^^^^^^^^^^^^

- ``app.printer.print_file(filename)`` has lost its ``copies`` argument.
- The option ``[PRINTER][pictures_per_page]`` is no longer managed by ``pibooth``. The custom
  printer of the :doc:`examples` provides it, with the same name and the same values: the
  value of a 2.x configuration file is used as soon as the plugin is loaded.
- A plugin can now return its own printer with the ``pibooth_setup_printer`` hook, instead of
  replacing ``app.printer``.
- The event ``pibooth.printer.PRINTER_TASKS_UPDATED`` becomes
  ``pibooth.evts.EVT_PIBOOTH_PRINTER_UPDATE``, and its attribute ``evt`` becomes ``notification``.

.. _migrate_names:

Renamed or removed names
^^^^^^^^^^^^^^^^^^^^^^^^

.. list-table::
   :header-rows: 1
   :widths: 50 50

   * - 2.x
     - 3
   * - ``pibooth.booth.PiApplication``
     - ``pibooth.app.PiboothApplication``
   * - ``pibooth.config.PiConfigParser``
     - ``pibooth.config.PiboothConfigParser``
   * - ``pibooth.plugins.PiPluginManager``
     - ``pibooth.plugins.PiboothPluginManager``
   * - ``pibooth.view.PiWindow``
     - ``pibooth.view.PygameWindow``
   * - ``pibooth.utils.PoolingTimer``
     - ``pibooth.utils.PollingTimer``
   * - ``pibooth.pictures.get_pygame_image``
     - ``pibooth.pictures.load_pygame_image`` then ``transform_pygame_image``, or an ``ImageSprite``
   * - ``pibooth.pictures.get_pygame_layout_image``
     - ``pibooth.pictures.get_layout_asset``
   * - ``pibooth.view.background`` (including ``multiline_text_to_surfaces``)
     - removed, use a ``TextSprite`` or ``pibooth.pictures.text_to_pygame_image``
   * - ``[CONTROLS][picture_btn_pin]``
     - ``[CONTROLS][capture_btn_pin]``
   * - ``[CONTROLS][picture_led_pin]``
     - ``[CONTROLS][capture_led_pin]``
   * - ``[WINDOW][preview_stop_on_capture]``
     - removed

Declare the compatibility
^^^^^^^^^^^^^^^^^^^^^^^^^

A plugin adapted to ``pibooth`` 3 shall require it, in order that ``pip`` never installs it
with 2.x:

.. code-block:: python

    install_requires=['pibooth>=3.0.0b1,<4']

If the plugin is not adapted yet, publish a version requiring ``pibooth>=2.0.0,<3``: without
an upper limit, ``pip`` accepts to install it with ``pibooth`` 3.

The same code can support both versions when the differences are small:

.. code-block:: python

    try:
        from pibooth import evts  # pibooth 3
    except ImportError:
        evts = None  # pibooth 2.x

    def find_capture_event(app, events):
        if evts:
            return evts.find_event(events, evts.EVT_PIBOOTH_CAPTURE)
        return app.find_capture_event(events)

Test the plugin
^^^^^^^^^^^^^^^

1. Install the pre-release in a virtual environment: ``pip install --pre pibooth``.
2. Declare the plugin in ``[GENERAL][plugins]``, set ``[GENERAL][debug]`` to ``True`` and start
   ``pibooth -v``: in debug mode an exception stops the application, instead of being hidden
   behind the "Oops" screen.
3. Do two sequences in a row, resize the window, and open then close the settings menu:
   a sprite created twice or a state not reset is seen there.
