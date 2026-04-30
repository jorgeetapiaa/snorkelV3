with Interfaces.C;
with Interfaces.C.Strings;
with System;

package LMDB_Thin is

   use Interfaces.C;
   use Interfaces.C.Strings;

   type MDB_env is limited private;
   type MDB_txn is limited private;
   type MDB_env_Access is access all MDB_env;
   type MDB_txn_Access is access all MDB_txn;
   type MDB_env_Ptr is access all MDB_env_Access;
   type MDB_txn_Ptr is access all MDB_txn_Access;

   type MDB_dbi is new unsigned;

   type MDB_val is record
      mv_size : size_t;
      mv_data : System.Address;
   end record;
   pragma Convention (C, MDB_val);

   MDB_CREATE   : constant unsigned := 16#40000#;
   MDB_NOSUBDIR : constant unsigned := 16#4000#;
   MDB_NEXT     : constant unsigned := 8;
   MDB_FIRST    : constant unsigned := 0;

   type MDB_cursor is limited private;
   type MDB_cursor_Access is access all MDB_cursor;
   type MDB_cursor_Ptr is access all MDB_cursor_Access;

   function mdb_env_create (env : MDB_env_Ptr) return int;
   pragma Import (C, mdb_env_create, "mdb_env_create");

   function mdb_env_set_mapsize (env : MDB_env_Access; size : size_t) return int;
   pragma Import (C, mdb_env_set_mapsize, "mdb_env_set_mapsize");

   function mdb_env_open (env : MDB_env_Access; path : chars_ptr;
                          flags : unsigned; mode : unsigned) return int;
   pragma Import (C, mdb_env_open, "mdb_env_open");

   procedure mdb_env_close (env : MDB_env_Access);
   pragma Import (C, mdb_env_close, "mdb_env_close");

   function mdb_txn_begin (env : MDB_env_Access; parent : MDB_txn_Access;
                           flags : unsigned; txn : MDB_txn_Ptr) return int;
   pragma Import (C, mdb_txn_begin, "mdb_txn_begin");

   function mdb_txn_commit (txn : MDB_txn_Access) return int;
   pragma Import (C, mdb_txn_commit, "mdb_txn_commit");

   procedure mdb_txn_abort (txn : MDB_txn_Access);
   pragma Import (C, mdb_txn_abort, "mdb_txn_abort");

   function mdb_dbi_open (txn : MDB_txn_Access; name : chars_ptr;
                          flags : unsigned; dbi : access MDB_dbi) return int;
   pragma Import (C, mdb_dbi_open, "mdb_dbi_open");

   function mdb_put (txn : MDB_txn_Access; dbi : MDB_dbi;
                     key : access MDB_val; data : access MDB_val;
                     flags : unsigned) return int;
   pragma Import (C, mdb_put, "mdb_put");

   function mdb_get (txn : MDB_txn_Access; dbi : MDB_dbi;
                     key : access MDB_val; data : access MDB_val) return int;
   pragma Import (C, mdb_get, "mdb_get");

   function mdb_cursor_open (txn : MDB_txn_Access; dbi : MDB_dbi;
                             cursor : MDB_cursor_Ptr) return int;
   pragma Import (C, mdb_cursor_open, "mdb_cursor_open");

   function mdb_cursor_get (cursor : MDB_cursor_Access;
                            key : access MDB_val; data : access MDB_val;
                            op : unsigned) return int;
   pragma Import (C, mdb_cursor_get, "mdb_cursor_get");

   procedure mdb_cursor_close (cursor : MDB_cursor_Access);
   pragma Import (C, mdb_cursor_close, "mdb_cursor_close");

private
   type MDB_env is null record;
   type MDB_txn is null record;
   type MDB_cursor is null record;
end LMDB_Thin;
