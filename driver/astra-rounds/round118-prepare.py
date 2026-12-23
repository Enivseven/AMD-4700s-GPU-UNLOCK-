from pathlib import Path as P
s=(P(P('round118-build-dir.txt').read_text().strip())/'amd/amdgpu/gfx_v10_0.c').read_text()
P('round118-shader.c').write_text(s[s.index('static bool prime_shader_trial;'):s.index('/* Normal scheduler initialization follows')])
P('round118-scheduler.c').write_text(s[s.index('static int gfx10_sched118('):s.index('/* Keep failed-dispatch memory')])
for f in ['irq.c','irq-test.c','cleanup-test.py','post.py','capture.sh','once.sh','test.py','scheduler-test.c']:
 a=P('round117-'+f).read_text().replace('117','118')
 if f=='irq.c': assert a in s
 if f=='once.sh':
  a=a.replace('round116','round117').replace('bda36c58f2428590c105f4a6a8adb1012927a08f','93e47a69687623b11844ade5374483f8d80e41e7').replace(P('round117.sha256').read_text().split()[0],'HASH_TO_SET').replace('check=0 result=0','check=0 result=-5').replace('result=0 diagnostic','result=-5 diagnostic')
  i=a.index('test "$(echo "$events" |grep -c \'kcq93 after-dispatch')
  j=a.index('echo "$events" |grep -q \'kcq93 unmap=',i)
  a=a[:i]+"""test "$(echo "$events" |grep -c 'sched117 trial=')" = 1
echo "$events" |grep -q 'sched117 trial=1 start=1 emitted=3 completed=3 status=1'
echo "$events" |grep -q 'sched117 jobs=0 credits=0 rc=-5'
echo "$events" |grep -q 'kcq93 unmapped queue=1.0.0 active=0x0 .*err=0x0 fault=0x0'
"""+a[j:]
 if f=='test.py':
  a=a.replace('struct amdgpu_device {void *dev;', '''struct amdgpu_vmid_mgr {struct {struct dma_fence *pasid_mapping;} ids[1];};
struct amdgpu_device {void *dev;u64 fence_context;struct {struct amdgpu_vmid_mgr id_mgr[1];}vm_manager;''').replace('}fence_drv;};','}fence_drv;int idx,vm_hub;};').replace('struct dma_fence {int refs;};','struct dma_fence {int refs;u64 context,seqno;};').replace('static struct dma_fence stub;', 'static struct dma_fence stub,vm;').replace('mode==17||mode==18?-EIO:1','mode==17||mode==18||(mode==23&&(d)==&vm)?-EIO:1').replace('if(mode!=19)q->fence_drv.last_seq++;','''if(mode!=19)q->fence_drv.last_seq++;
 if((mode==0||mode>=20)&&issued==1){
 vm.context=mode==21;vm.seqno=mode==22?1:2;
 q->adev->vm_manager.id_mgr[0].ids[0].pasid_mapping=mode==20?NULL:&vm;
 q->fence_drv.sync_seq++;q->fence_drv.last_seq++;
 }''').replace('mode<20','mode<24').replace('PASS mock','PASS verified VM mapping fence, absent/wrong ring/stale/error mapping rejection, mock')
 P('round118-'+f).write_text(a)
