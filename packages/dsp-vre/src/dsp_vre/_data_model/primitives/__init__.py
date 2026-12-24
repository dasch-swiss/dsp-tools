"""
The primitives of the data model: each function writes one item, or reads what a write needs.

The server accepts a write into a data model only with the date of the last change, and the answer holds the next date.
Thus the success of each write into a data model holds the next version, and the next write takes it.
After a failure, the caller has no version, and the next write reads it.
A visibility is not a part of a data model on the server, thus its write needs no version.
"""
