# enterfix: Enter works after a click in the viewport

[← Serpentine3D Labs](../README.md)

In Serpentine3D 0.13.1, pressing Enter at a command's prompt does nothing if
your last click was in a viewport: run `move`, click the objects, press
Enter, and Move is still asking for objects
([#187](https://github.com/chisomobanzi/Serpentine3D/issues/187)).

The fix is merged into Serpentine3D
([#188](https://github.com/chisomobanzi/Serpentine3D/pull/188)) and will be
in its next release. Until then, this plugin adds the same fix to the app
you have. It has no command: once installed, Enter in a viewport answers
the prompt exactly as Enter in the command line does, using anything typed
there. Enter with no command running still repeats the last command.

When you install a Serpentine3D release that has the fix, the plugin sees
it and does nothing; delete it then.

## Where the code lives

The fix itself is in Serpentine3D, from the
[`enter-from-a-viewport` branch](https://github.com/SlapBackers/Serpentine3D/tree/enter-from-a-viewport).
This plugin applies the same few lines to the window at startup.
