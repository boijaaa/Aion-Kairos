from study import *
def blind(late=False):
    arr=[]
    for a in arms:
        src=load('source.json')
        for t in ([9] if late else range(5)):
            prompts=load(f'in/{a}{t}.json')
            replies=output(a,t)
            assert set(replies)==set(prompts)
            for key,prompt in prompts.items():
                n=int(key[1:])-1
                if t in (0,4,9):
                    i=ordered(range(12),300+t)[n]
                    fact=prompt
                else:
                    i=ordered(range((t-1)*6,t*6),401+t)[n]
                    fact=src[i][0]
                arr.append(dict(arm=a,t=t,key=key,item=i+1,fact=fact,prompt=prompt,reply=replies[key]))
    for n,r in enumerate(ordered(arr,344+late),1):yield dict(blind=n+126*late,**r)
if __name__=='__main__':
    import sys
    for r in blind(int(sys.argv[1])>126):
        if int(sys.argv[1])<=r['blind']<=int(sys.argv[2]):print(r['blind'],r['fact'][:14],r['reply'])
