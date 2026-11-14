# ── PyMySQL as mysqlclient replacement ───────────────────────────────────────
# This tells Django's MySQL backend to use PyMySQL instead of the C-based
# mysqlclient, which cannot be built on Python 3.14 on Windows without
# pre-installed MySQL headers.  PyMySQL is a pure-Python drop-in replacement.
import pymysql
pymysql.install_as_MySQLdb()
