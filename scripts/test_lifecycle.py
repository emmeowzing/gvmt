from lifecycle import stage

def s(text,code='',type=''):return stage(dict(text=text,action_code=code,type=type))
def test_veto_vs_sign():
 assert s('Vetoed by President.','E30000','President')=='Veto'
 assert s('Signed by President.','E30000','President')=='Signed'
 assert s('The Chair laid before the House the veto message from the President.','H40300','Veto')=='Floor/calendar'
def test_unknown():assert s('Unexpected record.','NEW','Novel')=='Other/unknown'
def test_outcomes():
 assert s('Failed of passage in House over veto','33000','Veto')=='Override failed'
 assert s('Passed House over veto','32000','Veto')=='Override passed'
 assert s('Became Public Law No: 119-1.')=='Law'
if __name__=='__main__':
 test_veto_vs_sign();test_unknown();test_outcomes();print('3 lifecycle tests passed')
