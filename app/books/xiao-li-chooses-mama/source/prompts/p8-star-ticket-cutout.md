# P8 independent star-ticket cutout

The existing \`words/cards/star-ticket.webp\` is a learning card and must not
be mounted as a scene object. This candidate crops the painted ticket itself
from that card, removes the surrounding navy square by deterministic alpha
extraction, and exports a transparent object cutout for the hand-to-paw handoff.

Source:

- \`app/books/xiao-li-chooses-mama/words/cards/star-ticket.webp\`

The ticket remains a raster paper/gouache object; the runtime only moves it
between Moonwan's hand anchor and Xiaoli's paw anchor.
