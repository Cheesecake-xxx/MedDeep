import numpy as np
from meddeep.concept_contrast import distribution,compare,train_priors

def test_distribution_and_compare():
 a=distribution(np.arange(196));b=distribution(np.arange(196)[::-1]);same=compare(a,a)
 assert np.isclose(a.sum(),1) and np.isclose(same['cosine'],1) and np.isclose(same['js_divergence'],0) and same['top_k_overlap']==1
 assert compare(a,b)['js_divergence']>0 and compare(a,b)['peak_distance_patches']>0

def test_train_only_prior_excludes_validation():
 a={'split':'train','width':224,'height':224,'bboxes':[{'label':'A','bbox':[0,0,16,16]}]}
 b={'split':'validation','width':224,'height':224,'bboxes':[{'label':'A','bbox':[208,208,16,16]}]}
 prior=train_priors([a,b])['A'];assert prior['count']==1 and prior['distribution'].argmax()==0
