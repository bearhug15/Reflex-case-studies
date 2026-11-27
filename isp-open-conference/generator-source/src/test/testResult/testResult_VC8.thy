theory testResult_VC8
	imports testResultTheory Requirements
begin
lemma
assumes base_inv:"inv(st0)"
	and st1:"st1=(setVarBool st0 ''inp_3'' inp_3)"
	and st2:"st2=(setVarBool st1 ''inp_2'' inp_2)"
	and st3:"st3=(setVarBool st2 ''inp_1'' inp_1)"
	and st4:"st4=(setVarBool st3 ''inp_0'' inp_0)"
	and st5:"st5=(setVarBool st4 ''inp_4'' inp_4)"
	and st5_state:"getPstate st5 ''Ctrl''=''goUp''"
	and st5_condition_11:"(\<not> (getVarBool st5 ''inp_3''))"
	and st5_condition_15:"(\<not> (getVarBool st5 ''inp_4''))"
	and st5_condition_16:"((getVarBool st5 ''inp_0'') \<or> (getVarBool st5 ''inp_1''))"
	and st6:"st6=reset st5"
	and st6_condition_18:"(ltime st6 ''Ctrl'' < 120000)"
	and st7:"st7=toEnv st6"
	and st_final:"st_final=st7"
shows "inv(st_final)"
end