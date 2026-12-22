# DicomBrowser
# Copyright (C) 2016-22 Eric Kerfoot, King's College London, all rights reserved
#
# This file is part of DicomBrowser.
#
# DicomBrowser is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# DicomBrowser is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License along
# with this program (LICENSE.txt).  If not, see <http://www.gnu.org/licenses/>


import re

from PyQt5 import QtGui

from dicombrowser.dicom import KEYWORD_NAME_MAP


def _get_elem_value_str(elem, max_value_len):
    value = str(elem.value)

    if elem.name == "Pixel Data":
        value = f"{len(elem.value)}"
    elif len(value) > max_value_len:
        value = value[:max_value_len] + "..."

    try:
        value = value.decode("ascii")
        if "\n" in value or "\r" in value:  # multiline text data should be shown as repr
            value = repr(value)
    except:
        pass

    return value


def _get_elem_tag_str(elem):
    return f"{elem.tag.group:04x},{elem.tag.elem:04x}"


def iter_str_attrs(dcm, regex=None, max_value_len=256, prefix=""):
    """Generates (name, tag, value) string triples from the elements of `dcm` recursively."""
    for elem in dcm:
        tag = _get_elem_tag_str(elem)

        if elem.VR == "SQ":
            yield prefix + elem.name, tag, f"-- {len(elem.value)} Items --"

            for subvalue in elem:
                yield from iter_str_attrs(subvalue, regex, max_value_len, prefix + "  ")
                yield prefix + "  ----", "----", "----"
        else:
            value = _get_elem_value_str(elem, max_value_len)
            if not regex or re.search(regex, f"{elem.name} {tag} {value}", re.DOTALL) is not None:
                yield prefix + elem.name, tag, value


class AttrItemModel(QtGui.QStandardItemModel):
    """Manages a list of attributes from a single Dicom file."""

    def fill_attrs(self, dcm, columns, regex=None, max_value_len=256):
        self.clear()
        self.setHorizontalHeaderLabels(columns)
        self._iter_attrs(dcm, self, regex, max_value_len)

    def _iter_attrs(self, dcm, parent, regex=None, max_value_len=256):
        for elem in dcm:
            tag = _get_elem_tag_str(elem)
            value = _get_elem_value_str(elem, max_value_len)
            elem_parent = QtGui.QStandardItem(str(elem.name))
            tagitem = QtGui.QStandardItem(tag)

            if not regex or re.search(regex, f"{elem.name} {tag} {value}", re.DOTALL) is not None:
                if elem.VR == "SQ":
                    value = f"-- {len(elem.value)} Items --"
                    for i, item in enumerate(elem):
                        item_parent = QtGui.QStandardItem(f"-- {i} --")
                        self._iter_attrs(item, item_parent, regex, max_value_len)

                        # discard items entirely whose children have been filtered out
                        if not regex or item_parent.hasChildren():
                            elem_parent.appendRow(item_parent)

                parent.appendRow([elem_parent, tagitem, QtGui.QStandardItem(value)])


class SeriesTreeModel(QtGui.QStandardItemModel):
    """Represents the tree of Dicom series organised under nodes for each source file/directory."""

    def __init__(self, columns, data={}, parent=None):
        super().__init__(parent)
        self.columns = columns
        self.data = dict(data)

        self.setHorizontalHeaderLabels([KEYWORD_NAME_MAP[s] for s in self.columns])

    def add_source(self, srcname, dataobjs, values):
        parent = QtGui.QStandardItem(srcname)

        for dataobj, row in zip(dataobjs, values):
            rowitems = []

            for v in row:
                item = QtGui.QStandardItem(v)
                item.setData(dataobj)
                rowitems.append(item)

            parent.appendRow(rowitems)

        self.appendRow(parent)
