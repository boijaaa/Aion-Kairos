from fix import *
changes=[(p,) for p in options()]
diff=compare(changes)
write_changes('06',changes,diff)
