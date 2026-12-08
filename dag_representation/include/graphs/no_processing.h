#ifndef NO_PROCESSING_GRAPH_H
#define NO_PROCESSING_GRAPH_H

#include "processing_type_policy.h"

/************************************************************** 
 * 
 * Class: No_processing
 *
 * Policy class for graph processing that performs nothing
 * 
 **************************************************************/

class No_processing : public Processing_type_policy  {

public:

	inline void process(void* obj) const override { return; } 

};

#endif
