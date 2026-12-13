.. _cli:

ZPUI commandline
================

ZPUI commandline comes stock with the ZPUI install, and helps you manipulate the ZPUI instance currently running.
You can summon it simply by running ``zpuic``:

.. code:: bash

    # zpuic

You might need to use ``sudo`` in front of any of the commands mentioned.

``zpuic fg``
------------

This is a command to bring ZPUI out of background. If you use the "Return to console" option and now want to bring ZPUI back,
simply run ``zpuic fg`` (or ``sudo zpuic fg``) to get it foreground again.

``zpuic threads``
-----------------

This is a command to have ZPUI dump state of all currently running threads. Run it and see thread state in ZPUI output,
either while running it directly, or by watching ``sudo zpuic log``. Use ``sudo`` if necessary.

``zpuic rc``
------------

Drops you into a remote shell in ZPUI ``main.py``, as long as ``rshell`` is installed and available.
Again, use ``sudo`` as necessary.

``zpuic log``
-------------

A shortcut to ``journalctl -fu zpui.service``, letting you continuously watch ZPUI log output while it's running
as a service. Add ``sudo`` as required.

``zpuic restart/start/stop``
----------------------------

A shortcut to ``systemctl restart/start/stop zpui.service``. Add ``sudo`` as required.
