#ifndef PROCESSING_TYPE_POLICY_H
#define PROCESSING_TYPE_POLICY_H

#include "../common.h"
#include "../test_utils.h"

/************************************************************** 
 * 
 * Class: Processing_type_policy
 * 
 **************************************************************/

class Processing_type_policy 
{

public:

	Processing_type_policy() = default;

    virtual void process(void* obj) const = 0; 

    virtual ~Processing_type_policy() = default;

};

#endif
