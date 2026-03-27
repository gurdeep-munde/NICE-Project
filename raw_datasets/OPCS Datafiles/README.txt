OPCS XML Files.

Copyright 2025 NHS England.

Attribute names have been selected to correspond as closely as possible to the documentation of the flat data files.

For further documentation of the particulars of each file, see the enclosed schemas.

--- codes.xml ---

Codes & Titles file

Notable differences to flat data file : none.

--- meta.xml ---

Metadata file

Notable differences to flat data file :

* Codes are presented in their dotted form for consistency with the form used in all the other files and all human-readable representations of OPCS. The undotted format should be generated as required.
* METHOD_DELIVERY field is presented as a single integer corresponding to the relevant DELIVERY METHOD CODE, rather than an array of characters. Absence of the attribute corresponds to the "no check required" value.
* The populated (but documented to have no use) SELECTION_INDICATORS field is omitted
* All non-populated fields are absent

--- toce.xml ---

Table of Coding Equivalences

Notable differences to Excel data file : none.
