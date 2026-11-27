theory testResult_VC20
	imports testResultTheory Requirements
begin
lemma
assumes base_inv:"inv(st0)"
	and st1:"st1=(setVarBool st0 ''inp_3'' inp_3)"
	and st2:"st2=(setVarBool st1 ''inp_2'' inp_2)"
	and st3:"st3=(setVarBool st2 ''inp_1'' inp_1)"
	and st4:"st4=(setVarBool st3 ''inp_0'' inp_0)"
	and st5:"st5=(setVarBool st4 ''inp_4'' inp_4)"
	and st5_state:"getPstate st5 ''Ctrl''=''stuckState''"
	and st6:"st6=(setVarBool st5 ''out_0'' False)"
	and st7:"st7=(setVarBool st6 ''out_1'' False)"
	and st7_condition_39:"(\<not> (getVarBool st7 ''inp_3''))"
	and st7_condition_43:"(\<not> (getVarBool st7 ''inp_4''))"
	and st7_condition_44:"(ltime st7 ''Ctrl'' \<ge> 1000)"
	and st7_condition_48:"(\<not> (getVarBool st7 ''_moving''))"
	and st8:"st8=setPstate st7 ''Ctrl'' ''motionless''"
	and st9:"st9=toEnv st8"
	and st_final:"st_final=st9"
shows "inv(st_final)"
end