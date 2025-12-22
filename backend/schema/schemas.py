def individual_serial_ModelPipelineTraining(modeltraining) -> dict:
    return {
        'id': str(modeltraining['_id']),
        'modelnumber': [modeltraining['modelnumber']],
        'lossgraph': [modeltraining['lossgraph']],
        'accuracygraph': [modeltraining['accuracygraph']],
        'mse': [modeltraining['mse']],
        'accuracy': [modeltraining['accuracy']],
        'mse_list': [modeltraining['mse_list']],
        'acc_list': [modeltraining['acc_list']],
        'deploy': [modeltraining['deploy']],
    }


def list_serial_ModelPipelineTraining(modeltrainings) -> list:
    return [individual_serial_ModelPipelineTraining(modeltraining) for modeltraining in modeltrainings]


def individual_serial_DeploymentPipeline(model) -> dict:
    return {
        'deploy': [model['deploy']],
        'modelnumber': [model['modelnumber']],
        'trainingtime': [model['trainingtime']],
        'accuracy': [model['accuracy']],
        'mse': [model['mse']],
        'user': [model['user']],
        'stock': [model['stock']],
        'note': [model['note']],
        'hyper': [model['hyper']],
    }


def list_serial_DeploymentPipeline(models) -> list:
    return [individual_serial_DeploymentPipeline(model) for model in models]
