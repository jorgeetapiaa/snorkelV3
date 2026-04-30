with Ada.Text_IO;
with Ada.Command_Line;

procedure Main is
   use Ada.Text_IO;
   use Ada.Command_Line;
begin
   if Argument_Count < 1 then
      Put_Line ("Usage: joint_assess <store|query|list|analyze|report>");
      return;
   end if;

   Put_Line ("Not yet implemented: " & Argument (1));
end Main;
